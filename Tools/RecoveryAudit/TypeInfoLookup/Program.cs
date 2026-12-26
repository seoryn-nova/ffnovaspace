using System.Reflection;
using AssetRipper.Primitives;
using LibMC2IL;
using LibMC2IL.BinaryStructures;
using LibMC2IL.Metadata;
using LibMC2IL.Reflection;

internal static class Program
{
    private sealed record Target(string Label, ulong TypeInfoSlot, int ExpectedStaticOffset);

    private static readonly Target[] Targets =
    {
        new("COWGameEntry.Restart source class candidate", 0x0404C3D8UL, 1608),
        new("COWGameEntry.Restart destination class candidate", 0x04055D6CUL, 8)
    };

    private static int Main(string[] args)
    {
        if (args.Length != 2)
        {
            Console.Error.WriteLine("Usage: TypeInfoLookup <libil2cpp.so> <global-metadata.dat>");
            return 2;
        }

        try
        {
            var binaryBytes = File.ReadAllBytes(args[0]);
            var unityVersion = UnityVersion.Parse("2018.4.11f1");
            var context = LibMC2ILContextBuilder.BuildFromFiles(args[0], args[1], unityVersion);
            Console.WriteLine("MetadataVersion=" + context.Metadata.MetadataVersion);
            Console.WriteLine("PointerSizeBytes=" + context.Binary.PointerSizeBytes);

            foreach (var target in Targets)
                InspectTarget(context, binaryBytes, target);

            foreach (var expectedOffset in new[] { 1608, 8 })
                SearchStaticFieldOffset(context, expectedOffset);

            VerifyStaticField(context,
                "COW.GameVarDef", "TcpBackgroundDeactiveTime_Android",
                1608, "System.Single");
            VerifyStaticField(context,
                "GCommon.TCPParameters", "BACKGROUND_DEACTIVE_TIME",
                8, "System.Double");

            Console.WriteLine("PASS: original Restart static transfer verified: " +
                "COW.GameVarDef.TcpBackgroundDeactiveTime_Android (float, +1608) -> " +
                "GCommon.TCPParameters.BACKGROUND_DEACTIVE_TIME (double, +8).");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }

    private static void InspectTarget(LibMC2ILContext context, byte[] binaryBytes, Target target)
    {
        Console.WriteLine();
        Console.WriteLine("TARGET=" + target.Label);
        Console.WriteLine("TYPE_INFO_SLOT=0x" + target.TypeInfoSlot.ToString("X8"));

        var rawGlobal = context.GetAnyGlobalByAddress(target.TypeInfoSlot);
        Console.WriteLine("METADATA_USAGE=" + (rawGlobal?.ToString() ?? "<not mapped>"));
        Console.WriteLine("METADATA_USAGE_KIND=" + (rawGlobal?.Type.ToString() ?? "<none>"));

        var il2cppType = context.GetTypeGlobalByAddress(target.TypeInfoSlot);
        if (il2cppType != null)
        {
            Console.WriteLine("IL2CPP_TYPE=" + il2cppType);
            var typeDefinition = il2cppType.CoerceToUnderlyingTypeDefinition();
            Console.WriteLine("TYPE_NAME=" + typeDefinition.FullName);
            Console.WriteLine("ASSEMBLY=" + typeDefinition.DeclaringAssembly?.Name);
        }

        var rawClassPointer = context.Binary.ReadPointerAtVirtualAddress(target.TypeInfoSlot);
        Console.WriteLine("RAW_CLASS_POINTER=0x" + rawClassPointer.ToString("X8"));
        if (rawClassPointer == 0)
        {
            Console.WriteLine("CLASS_POINTER_STATE=NULL_IN_FILE_IMAGE");
            return;
        }

        Console.WriteLine("CLASS_POINTER_MAPPED=" +
            context.Binary.TryMapVirtualAddressToRaw(rawClassPointer, out var rawOffset));
        Console.WriteLine("CLASS_POINTER_FILE_OFFSET=" +
            (context.Binary.TryMapVirtualAddressToRaw(rawClassPointer, out rawOffset)
                ? "0x" + rawOffset.ToString("X")
                : "<not file-backed>"));

        // A 32-bit Il2CppClass stores its name and namespace as pointers near
        // the beginning of the structure. Probe all pointer-aligned members
        // and report only valid printable strings, rather than assuming a
        // version-specific complete Il2CppClass layout.
        for (ulong offset = 0; offset <= 0xA0; offset += 4)
        {
            ulong pointer;
            try
            {
                pointer = context.Binary.ReadPointerAtVirtualAddress(rawClassPointer + offset);
            }
            catch
            {
                continue;
            }

            var value = ReadPrintableCString(context, binaryBytes, pointer);
            if (value != null)
                Console.WriteLine("CLASS_STRING_MEMBER offset=0x" + offset.ToString("X") +
                                  " pointer=0x" + pointer.ToString("X8") + " value=" + value);
        }

        // Dump the first 0xA0 bytes if this is a file-backed structure. This
        // lets us cross-check the observed layout without writing to the input.
        if (context.Binary.TryMapVirtualAddressToRaw(rawClassPointer, out var classRawOffset))
        {
            var start = (int)classRawOffset;
            var length = Math.Min(0xA0, binaryBytes.Length - start);
            if (length > 0)
                Console.WriteLine("CLASS_RAW_HEX=" +
                    Convert.ToHexString(binaryBytes.AsSpan(start, length)));
        }
    }

    private static string? ReadPrintableCString(LibMC2ILContext context, byte[] binaryBytes, ulong address)
    {
        if (address == 0 ||
            !context.Binary.TryMapVirtualAddressToRaw(address, out var rawOffset) ||
            rawOffset < 0 || rawOffset >= binaryBytes.Length)
            return null;

        var start = (int)rawOffset;
        var end = start;
        var maximum = Math.Min(binaryBytes.Length, start + 96);
        while (end < maximum && binaryBytes[end] != 0)
        {
            var b = binaryBytes[end];
            if (b < 0x20 || b > 0x7E)
                return null;
            end++;
        }

        if (end == start || end >= maximum || end - start > 80)
            return null;

        return System.Text.Encoding.ASCII.GetString(binaryBytes, start, end - start);
    }


    private static void VerifyStaticField(
        LibMC2ILContext context,
        string typeName,
        string fieldName,
        int expectedOffset,
        string expectedFieldType)
    {
        var typeMatches = context.Metadata.typeDefs
            .Where(type => type.FullName == typeName)
            .ToArray();

        if (typeMatches.Length != 1)
            throw new InvalidOperationException(
                "Expected one metadata type " + typeName + "; found " + typeMatches.Length + ".");

        var typeDefinition = typeMatches[0];
        var fieldMatches = (typeDefinition.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
            .Where(field =>
                field.Field.Name == fieldName &&
                (field.Attributes & FieldAttributes.Static) != 0)
            .ToArray();

        if (fieldMatches.Length != 1)
            throw new InvalidOperationException(
                "Expected one static field " + typeName + "." + fieldName +
                "; found " + fieldMatches.Length + ".");

        var fieldInfo = fieldMatches[0];
        var actualFieldType = fieldInfo.Field.FieldType?.ToString() ?? "<null>";

        if (fieldInfo.FieldOffset != expectedOffset || actualFieldType != expectedFieldType)
            throw new InvalidOperationException(
                "Static field metadata mismatch for " + typeName + "." + fieldName +
                ": expected offset=" + expectedOffset + " type=" + expectedFieldType +
                ", got offset=" + fieldInfo.FieldOffset + " type=" + actualFieldType + ".");

        Console.WriteLine(
            "VERIFIED_STATIC_TRANSFER_FIELD type=" + typeName +
            " field=" + fieldName +
            " fieldType=" + actualFieldType +
            " offset=" + fieldInfo.FieldOffset +
            " hasCctor=" + typeDefinition.HasCctor);
    }

    private static void SearchStaticFieldOffset(LibMC2ILContext context, int expectedOffset)
    {
        Console.WriteLine();
        Console.WriteLine("STATIC_FIELD_OFFSET_SEARCH=" + expectedOffset);
        var matchCount = 0;

        foreach (var typeDefinition in context.Metadata.typeDefs)
        {
            Il2CppFieldReflectionData[]? fields;
            try
            {
                fields = typeDefinition.FieldInfos;
            }
            catch (Exception ex)
            {
                Console.WriteLine("FIELD_INFO_READ_WARNING type=" + typeDefinition.FullName +
                                  " error=" + ex.GetType().Name);
                continue;
            }

            if (fields == null)
                continue;

            foreach (var fieldInfo in fields)
            {
                var isStatic = (fieldInfo.Attributes & FieldAttributes.Static) != 0;
                if (!isStatic || fieldInfo.FieldOffset != expectedOffset)
                    continue;

                matchCount++;
                Console.WriteLine(
                    "MATCH type=" + typeDefinition.FullName +
                    " assembly=" + typeDefinition.DeclaringAssembly?.Name +
                    " field=" + fieldInfo.Field.Name +
                    " fieldType=" + fieldInfo.Field.FieldType +
                    " offset=" + fieldInfo.FieldOffset +
                    " hasCctor=" + typeDefinition.HasCctor);
            }
        }

        Console.WriteLine("MATCH_COUNT=" + matchCount);
    }
}
