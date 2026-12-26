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
            var unityVersion = UnityVersion.Parse("2018.4.11f1");
            var context = LibMC2ILContextBuilder.BuildFromFiles(args[0], args[1], unityVersion);
            Console.WriteLine("MetadataVersion=" + context.Metadata.MetadataVersion);
            Console.WriteLine("PointerSizeBytes=" + context.Binary.PointerSizeBytes);

            foreach (var target in Targets)
                InspectTarget(context, target);

            Console.WriteLine("PASS: all requested TypeInfo slots were inspected.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }

    private static void InspectTarget(LibMC2ILContext context, Target target)
    {
        Console.WriteLine();
        Console.WriteLine("TARGET=" + target.Label);
        Console.WriteLine("TYPE_INFO_SLOT=0x" + target.TypeInfoSlot.ToString("X8"));

        var rawGlobal = context.GetAnyGlobalByAddress(target.TypeInfoSlot);
        Console.WriteLine("GLOBAL=" + (rawGlobal?.ToString() ?? "<not mapped>"));
        Console.WriteLine("GLOBAL_TYPE=" + (rawGlobal?.Type.ToString() ?? "<none>"));

        var il2cppType = context.GetTypeGlobalByAddress(target.TypeInfoSlot);
        if (il2cppType == null)
        {
            Console.WriteLine("TYPE_RESOLUTION=FAILED");
            return;
        }

        Console.WriteLine("IL2CPP_TYPE=" + il2cppType);
        var typeDefinition = il2cppType.CoerceToUnderlyingTypeDefinition();
        Console.WriteLine("TYPE_NAME=" + typeDefinition.FullName);
        Console.WriteLine("ASSEMBLY=" + typeDefinition.DeclaringAssembly?.Name);
        Console.WriteLine("HAS_CCTOR=" + typeDefinition.HasCctor);
        Console.WriteLine("FIELD_COUNT=" + typeDefinition.FieldCount);

        var matches = new List<string>();
        foreach (var fieldInfo in typeDefinition.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
        {
            var isStatic = (fieldInfo.Attributes & FieldAttributes.Static) != 0;
            if (isStatic)
            {
                Console.WriteLine(
                    "STATIC_FIELD offset=" + fieldInfo.FieldOffset +
                    " name=" + fieldInfo.Field.Name +
                    " type=" + fieldInfo.Field.FieldType +
                    " default=" + (fieldInfo.DefaultValue?.ToString() ?? "<none>"));
            }

            if (isStatic && fieldInfo.FieldOffset == target.ExpectedStaticOffset)
                matches.Add(fieldInfo.Field.Name + " : " + fieldInfo.Field.FieldType);
        }

        Console.WriteLine(
            "EXPECTED_STATIC_OFFSET=" + target.ExpectedStaticOffset +
            " MATCHES=" + (matches.Count == 0 ? "<none>" : string.Join(" | ", matches)));

        var methods = typeDefinition.Methods ?? Array.Empty<Il2CppMethodDefinition>();
        foreach (var method in methods.Where(m =>
                     m.Name is ".cctor" or "cctor" ||
                     m.Name.Contains("Background", StringComparison.OrdinalIgnoreCase)))
        {
            Console.WriteLine("RELATED_METHOD=" + method.GlobalKey + " POINTER=0x" + method.MethodPointer.ToString("X8"));
        }
    }
}
