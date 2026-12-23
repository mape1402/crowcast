using CrowCast.ControlPlane.Protocol.V1;
using Google.Protobuf;

namespace CrowCast.Tests.ControlPlane;

public sealed class ProtocolWireTests
{
    [Theory]
    [InlineData(456L, "082A6A0308C803")]
    [InlineData(0L, "082A6A00")]
    public void Heartbeat_preserves_the_payload_case_and_frame_sequence(long observedUnixMs, string wireHex)
    {
        var wire = Convert.FromHexString(wireHex);
        var expected = new ObservationFrame
        {
            FrameSequence = 42,
            Heartbeat = new Heartbeat { ObservedUnixMs = observedUnixMs }
        };

        var parsed = ObservationFrame.Parser.ParseFrom(wire);

        Assert.Equal(ObservationFrame.PayloadOneofCase.Heartbeat, parsed.PayloadCase);
        Assert.Equal(42, parsed.FrameSequence);
        Assert.Equal(observedUnixMs, parsed.Heartbeat.ObservedUnixMs);
        Assert.Equal(wire, expected.ToByteArray());
    }

    [Fact]
    public void Control_plane_acceptance_preserves_the_schema_and_server_time()
    {
        AssertWireFormat("5205080110C803", new ControlPlaneFrame
        {
            Accepted = new Accepted { SchemaVersion = 1, ServerUnixMs = 456 }
        });
    }

    [Fact]
    public void Control_plane_acknowledgement_preserves_the_reported_sequence()
    {
        AssertWireFormat("5A02082A", new ControlPlaneFrame
        {
            Acknowledgement = new Acknowledgement { FrameSequence = 42 }
        });
    }

    private static void AssertWireFormat(string wireHex, ControlPlaneFrame expected)
    {
        var wire = Convert.FromHexString(wireHex);
        var parsed = ControlPlaneFrame.Parser.ParseFrom(wire);

        Assert.Equal(expected.PayloadCase, parsed.PayloadCase);
        Assert.Equal(expected, parsed);
        Assert.Equal(wire, expected.ToByteArray());
    }
}
