using System;
using FFNOVA.Recovered.FreeFire1622;

internal static class Program
{
    private static int Main()
    {
        TestBoundaryValues();
        TestRoundTripAcrossModeIds();
        TestDeterministicRandomDomain();
        Console.WriteLine("PASS: recovered config-ID arithmetic matches uint division/modulo across boundaries and 100,000 deterministic samples.");
        return 0;
    }

    private static void TestBoundaryValues()
    {
        uint[] values =
        {
            0u, 1u, 14u, 15u, 999u, 1000u, 1001u,
            1999u, 2000u, 2001u, 999999u, 1000000u,
            0x7FFFFFFFu, 0x80000000u, 0xFFFFFFFEu, 0xFFFFFFFFu
        };

        foreach (uint value in values)
        {
            Require(RecoveredMapConfigId.GetMapIDFromConfigID(value) == value / 1000u,
                "GetMapIDFromConfigID mismatch at " + value);
            Require(RecoveredMapConfigId.GetModeIDFromConfigID(value) == value % 1000u,
                "GetModeIDFromConfigID mismatch at " + value);
        }

        Require(RecoveredMapConfigId.MakeConfigID(1u, 15u) == 1015u,
            "Expected map 1 / mode 15 to produce configID 1015.");
        Require(RecoveredMapConfigId.MakeConfigID(1023u, 999u) == 1023999u,
            "Expected map 1023 / mode 999 to produce configID 1023999.");
    }

    private static void TestRoundTripAcrossModeIds()
    {
        uint[] mapIds = { 0u, 1u, 2u, 999u, 1000u, 0xFFFFFFu, 0xFFFFFFFFu };
        for (uint i = 0; i < mapIds.Length; i++)
        {
            for (uint mode = 0; mode < 1000u; mode++)
            {
                uint id = RecoveredMapConfigId.MakeConfigID(mapIds[i], mode);
                Require(RecoveredMapConfigId.GetMapIDFromConfigID(id) == id / 1000u,
                    "Map extraction mismatch after encoded ID " + id);
                Require(RecoveredMapConfigId.GetModeIDFromConfigID(id) == id % 1000u,
                    "Mode extraction mismatch after encoded ID " + id);
            }
        }
    }

    private static void TestDeterministicRandomDomain()
    {
        var random = new Random(16222026);
        var bytes = new byte[4];
        for (int i = 0; i < 100000; i++)
        {
            random.NextBytes(bytes);
            uint value = (uint)(bytes[0] | bytes[1] << 8 | bytes[2] << 16 | bytes[3] << 24);
            Require(RecoveredMapConfigId.GetMapIDFromConfigID(value) == value / 1000u,
                "Random map extraction mismatch at " + value);
            Require(RecoveredMapConfigId.GetModeIDFromConfigID(value) == value % 1000u,
                "Random mode extraction mismatch at " + value);
        }
    }

    private static void Require(bool condition, string message)
    {
        if (!condition)
            throw new InvalidOperationException(message);
    }
}
