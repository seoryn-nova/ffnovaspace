using System;

namespace FFNOVA.Recovered.FreeFire1622
{
    // Executable test mirror of the exact emitted MapConfigData arithmetic.
    // This class stays outside Assets until the original Unity script path,
    // class declaration, and MonoScript GUID are located and checked.
    public static class RecoveredMapConfigId
    {
        public static uint MakeConfigID(uint map_id, uint mode_id)
        {
            return unchecked(map_id * 1000u + mode_id);
        }

        public static uint GetMapIDFromConfigID(uint configID)
        {
            ulong num = configID;
            ulong num2 = 274877907uL;
            ulong num3 = num * num2;
            uint num4 = (uint)num3;
            return (uint)(num3 >> 32) >> 6;
        }

        public static uint GetModeIDFromConfigID(uint configID)
        {
            ulong num = configID;
            ulong num2 = 274877907uL;
            ulong num3 = num * num2;
            uint num4 = (uint)num3;
            uint num5 = ((uint)(num3 >> 32) >> 6) * 1000u;
            return configID - num5;
        }
    }
}
