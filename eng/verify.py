"""Read-only CrowCast qualification. This script never publishes or grants release authority."""
import argparse
import hashlib
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FRAMEWORKS = ('net10.0',)
INVENTORY = json.loads((ROOT / 'eng/package-inventory.json').read_text())
COVERAGE_POLICY = INVENTORY['coverage']
MINIMUMS = {'lines': Decimal(str(COVERAGE_POLICY['lineMinimum'])),
            'branches': Decimal(str(COVERAGE_POLICY['branchMinimum']))}


def version_arguments(explicit=None, environment=None):
    """Apply one consistent verification version without editing stable source metadata."""
    environment = os.environ if environment is None else environment
    values = {value for value in [explicit, *(environment.get(name) for name in
              ('INTERNAL_VERSION', 'PUBLIC_VERSION', 'PACKAGE_VERSION'))] if value}
    if len(values) > 1:
        raise ValueError('Conflicting verification versions.')
    if not values:
        return []
    version = values.pop()
    if not re.fullmatch(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z]+(?:[.-][0-9A-Za-z]+)*)?', version):
        raise ValueError('Invalid verification version.')
    return [f'-p:Version={version}', f'-p:PackageVersion={version}',
            f'-p:MinVerVersion={version}', f'-p:MinVerVersionOverride={version}',
            '-p:MinVerSkip=true', '-p:ContinuousIntegrationBuild=true']


def coverage_counts(path):
    """Fail closed on missing, malformed, empty or below-floor Cobertura evidence."""
    root = ET.parse(path).getroot()
    if root.tag != 'coverage':
        raise ValueError('Cobertura coverage root is required.')
    result = {}
    for kind in ('lines', 'branches'):
        covered = int(root.attrib[kind + '-covered'])
        total = int(root.attrib[kind + '-valid'])
        if total <= 0 or covered < 0 or covered > total:
            raise ValueError('Complete nonempty coverage counts are required.')
        percent = Decimal(covered) * 100 / Decimal(total)
        result[kind] = {'covered': covered, 'total': total, 'percent': str(percent)}
        if percent < MINIMUMS[kind]:
            raise ValueError(f'{kind} coverage {percent}% is below the reviewed baseline floor {MINIMUMS[kind]}%.')
    return result


def run(command, extra_environment=None):
    """Run fixed argv without passing publishing or agent credentials to source commands."""
    environment = dict(os.environ)
    for name in list(environment):
        if name in ('GH_TOKEN', 'GITHUB_TOKEN', 'NUGET_API_KEY') or name.endswith('_A2A_TOKEN'):
            environment.pop(name)
    environment.update(extra_environment or {})
    print('+ ' + ' '.join(command), flush=True)
    subprocess.run(command, cwd=ROOT, env=environment, check=True)


def select_coverage_report(paths):
    """Deduplicate identical collector/attachment copies; reject missing or conflicting datasets."""
    unique = {}
    for path in paths:
        unique.setdefault(hashlib.sha256(path.read_bytes()).hexdigest(), path)
    if len(unique) != 1:
        raise ValueError('Exactly one fresh unique consolidated Cobertura report is required.')
    return next(iter(unique.values()))


def validate_coverage_scope(path):
    """Require all nine shipping assemblies, including original generated protocol code; exclude samples and verifier fixtures."""
    root = ET.parse(path).getroot()
    names = [package.attrib.get('name') for package in root.findall('./packages/package')]
    expected = set(COVERAGE_POLICY['assemblies'])
    if len(names) != len(expected) or set(names) != expected:
        raise ValueError('Consolidated coverage must include exactly all evaluated library assemblies.')


def test(version):
    """Run the original net10 provider/UI suites and enforce the proposed measured70/58 gates."""
    report = ROOT / 'artifacts/coverage/coverage.cobertura.xml'
    raw = ROOT / 'artifacts/coverage/raw'
    if report.exists() or (raw.exists() and any(raw.iterdir())):
        raise ValueError('Fresh coverage evidence is required; retain prior evidence outside the checkout.')
    raw.mkdir(parents=True, exist_ok=True)
    results = ROOT / 'artifacts/test-results'
    temporary_root = ROOT / 'artifacts/test-tmp'
    temporary_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='crowcast-vstest-', dir=temporary_root) as temporary:
        run(['dotnet', 'test', 'tests/CrowCast.Tests/CrowCast.Tests.csproj', '-c', 'Release',
             '--no-build', '--no-restore', '--framework', 'net10.0', '-m:1', '-nr:false',
             '--logger', 'trx;LogFileName=CrowCast.Tests-net8.0.trx', '--results-directory', str(raw),
             '--collect:XPlat Code Coverage', *version],
            {'VSTEST_ARTIFACTS_DIRECTORY': temporary, 'TMPDIR': temporary})
    selected = select_coverage_report(sorted(raw.rglob('coverage.cobertura.xml')))
    validate_coverage_scope(selected)
    shutil.copyfile(selected, report)
    measured = coverage_counts(report)
    (report.parent / 'summary.json').write_text(json.dumps(measured, indent=2) + '\n')
    with tempfile.TemporaryDirectory(prefix='crowcast-symbols-', dir=temporary_root) as temporary:
        run(['dotnet', 'test', 'tests/CrowCast.SymbolVerification.Tests/CrowCast.SymbolVerification.Tests.csproj',
             '-c', 'Release', '--no-build', '--no-restore', '--framework', 'net10.0', '-m:1', '-nr:false',
             '--logger', 'trx;LogFileName=CrowCast.SymbolVerification.Tests-net10.0.trx',
             '--results-directory', str(results), *version], {'VSTEST_ARTIFACTS_DIRECTORY': temporary})
    print(json.dumps({'coverage': measured, 'lineMinimum': str(MINIMUMS['lines']),
                      'branchMinimum': str(MINIMUMS['branches'])}), flush=True)


def pack(version):
    """Validate that every shipping project produces both packages from the verified build."""
    with tempfile.TemporaryDirectory(prefix='crowcast-pack-') as temporary:
        for package in INVENTORY['packages']:
            package_id = package['id']
            output = Path(temporary) / package_id
            run(['dotnet', 'pack', package['project'], '-c', 'Release', '--no-build',
                 '--no-restore', '--output', str(output), '-m:1', '-nr:false', *version])
            primary = list(output.glob(f'{package_id}.*.nupkg'))
            if len(primary) != 1 or not primary[0].stat().st_size:
                raise ValueError(f'Missing or invalid validation package for {package_id}.')
            symbols = primary[0].with_suffix('.snupkg')
            if not symbols.is_file() or not symbols.stat().st_size:
                raise ValueError(f'Missing or empty validation symbols for {package_id}.')
            print(f'Validated {primary[0].name} and {symbols.name}.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['restore', 'build', 'test', 'pack', 'analyzers'])
    parser.add_argument('--version', help='Verification-only override; never a publication authorization.')
    args = parser.parse_args()
    version = version_arguments(args.version)
    if args.stage == 'restore':
        run(['dotnet', 'restore', 'CrowCast.sln', '-p:NuGetAudit=true', '-p:NuGetAuditMode=all',
             '-p:NuGetAuditLevel=low', '-p:TreatWarningsAsErrors=true', '-m:1', '-nr:false', *version])
    elif args.stage == 'build':
        run(['dotnet', 'build', 'CrowCast.sln', '-c', 'Release', '--no-restore', '-m:1', '-nr:false', *version])
    elif args.stage == 'pack':
        pack(version)
    elif args.stage == 'analyzers':
        run(['dotnet', 'build', 'CrowCast.sln', '-c', 'Release', '--no-restore', '-m:1', '-nr:false',
             '--no-incremental', '-p:RunAnalyzers=true', '-p:RunAnalyzersDuringBuild=true', '-p:TreatWarningsAsErrors=true', *version])
    else:
        test(version)


if __name__ == '__main__':
    main()
