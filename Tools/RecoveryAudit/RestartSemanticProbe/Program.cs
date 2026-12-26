using System.Reflection;
using AssetRipper.Primitives;
using LibMC2IL;
using LibMC2IL.Metadata;
using LibMC2IL.Reflection;

internal static class Program
{
    private static readonly (string Type, string Method, ulong Pointer)[] Targets =
    {
        ("COW.COWGameEntry", "Awake", 0x00A11110),
        ("COW.COWGameEntry", "Start", 0x00A16648),
        ("COW.COWGameEntry", "Restart", 0x00A183A4),
        ("COW.COWGameEntry", "RefreshConfigData", 0x00A12384),
        ("COW.COWGameEntry", "EnterFrontEndGame", 0x00A16EC8),
        ("*", "InitModules", 0x01E68A5C),
    };

    private static int Main(string[] args)
    {
        if (args.Length != 2)
        {
            Console.Error.WriteLine("Usage: RestartSemanticProbe <libil2cpp.so> <global-metadata.dat>");
            return 2;
        }

        try
        {
            var context = LibMC2ILContextBuilder.BuildFromFiles(
                args[0], args[1], UnityVersion.Parse("2018.4.11f1"));
            Console.WriteLine($"METADATA_VERSION={context.Metadata.MetadataVersion}");
            Console.WriteLine($"POINTER_SIZE={context.Binary.PointerSizeBytes}");

            DumpTypeMethods(context, "GCommon.ISingletonModule");
            DumpTypeMethods(context, "GCommon.SingletonModuleAppContext");
            DumpTypeMethods(context, "GCommon.BaseGame");
            DumpInstanceFields(context, "GCommon.BaseGame");
            DumpTypeMethods(context, "GCommon.BaseGameContext");
            DumpInstanceFields(context, "GCommon.BaseGameContext");
            DumpTypeMethods(context, "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0");
            DumpInstanceFields(context, "COW.COWGameEntry");
            DumpMethodsNamed(context, "LoadAndRun");
            DumpTypesContaining(context, "EnterFrontEndGame");
            DumpTypesContaining(context, "COWGameEntry");
            DumpTypesContaining(context, "COWGameBase");
            DumpTypesContaining(context, "UILauncherController");
            DumpTypesContaining(context, "UIBaseController");
            DumpTypesContaining(context, "UIBaseScene");

            DumpTypesContaining(context, "GameStartup");
            DumpTypesContaining(context, "UILauncherController");
            DumpMethodsNamed(context, "Close");
            DumpTypeMethods(context, "UnityEngine.SceneManagement.Scene");
            DumpTypeMethods(context, "COW.UILauncherController");
            DumpTypeMethods(context, "GCommon.UIBaseScene");
            DumpStaticField(context, "GCommon.UIBaseScene",
                "Instance", 8, "GCommon.UIBaseScene");
            DumpTypesContaining(context, "UIBaseController");
            DumpTypesContaining(context, "UIBaseScene");
            DumpMethodsNamed(context, "RemoveRootController");
            DumpMethodsNamed(context, "RemoveChild");
            DumpMethodsNamed(context, "OnUIClose");
            DumpMethodsNamed(context, "OnUIDestory");
            DumpMethodsNamed(context, "OnUIDestroy");
            DumpMethodsNamed(context, "OnDestroy");
            DumpMethodsNamed(context, "CloseLauncher");
            DumpMethodsNamed(context, "UnloadSceneAsync");

            foreach (var target in Targets)
            {
                var types = context.Metadata.typeDefs
                    .Where(t => target.Type == "*" || t.FullName == target.Type);
                var matches = types.SelectMany(type =>
                        (type.Methods ?? Array.Empty<Il2CppMethodDefinition>())
                        .Where(method => method.Name == target.Method)
                        .Select(method => (Type: type, Method: method)))
                    .Where(x => x.Method.MethodPointer == target.Pointer)
                    .ToArray();

                if (matches.Length != 1)
                    throw new InvalidOperationException(
                        $"Expected one {target.Type}::{target.Method} at 0x{target.Pointer:X8}; found {matches.Length}.");

                var type = matches[0].Type;
                var method = matches[0].Method;
                Console.WriteLine(string.Join(" ", new[]
                {
                    "METHOD",
                    $"type={type.FullName}",
                    $"name={method.Name}",
                    $"pointer=0x{method.MethodPointer:X8}",
                    $"is_static={method.IsStatic}",
                    $"attributes={method.Attributes}",
                    $"signature={method.HumanReadableSignature}",
                    $"token=0x{method.token:X8}",
                    $"parameters={method.parameterCount}",
                    $"has_cctor={type.HasCctor}",
                    $"type_token=0x{type.Token:X8}"
                }));
            }

            DumpStaticField(context, "COW.GameVarDef",
                "TcpBackgroundDeactiveTime_Android", 1608, "System.Single");
            DumpStaticField(context, "GCommon.TCPParameters",
                "BACKGROUND_DEACTIVE_TIME", 8, "System.Double");
            ValidateUiBaseSceneLifecycle(context);

            Console.WriteLine("PASS: exact method pointers, static flags and field metadata verified.");
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            return 1;
        }
    }


    private static void DumpTypeMethods(LibMC2ILContext context, string typeName)
    {
        var types = context.Metadata.typeDefs.Where(t => t.FullName == typeName).ToArray();
        if (types.Length != 1)
            throw new InvalidOperationException($"Expected one type {typeName}, got {types.Length}.");

        var type = types[0];
        Console.WriteLine($"TYPE type={type.FullName} token=0x{type.Token:X8} base_type={type.BaseType} interface={((type.Attributes & TypeAttributes.Interface) != 0)} value_type={type.IsValueType} native_size={type.Size} has_cctor={type.HasCctor}");

        var methods = type.Methods ?? Array.Empty<Il2CppMethodDefinition>();
        for (var index = 0; index < methods.Length; index++)
        {
            var method = methods[index];
            Console.WriteLine($"TYPE_METHOD type={type.FullName} index={index} name={method.Name} pointer=0x{method.MethodPointer:X8} static={method.IsStatic} slot={method.slot} token=0x{method.token:X8} signature={method.HumanReadableSignature}");
        }

        foreach (var field in type.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
        {
            Console.WriteLine($"TYPE_FIELD type={type.FullName} name={field.Field.Name} field_type={field.Field.FieldType} static={((field.Attributes & FieldAttributes.Static) != 0)} offset={field.FieldOffset}");

        if (typeName == "GCommon.SingletonModuleAppContext")
        {
            if (methods.All(method => method.Name != ".cctor"))
                throw new InvalidOperationException("SingletonModuleAppContext static constructor is missing from metadata.");
            if (methods.All(method => method.Name != "InitModules"))
                throw new InvalidOperationException("SingletonModuleAppContext.InitModules is missing from metadata.");
            if (!(type.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
                .Any(field => field.Field.Name == "Modules" && (field.Attributes & FieldAttributes.Static) != 0))
                throw new InvalidOperationException("Static Modules field is missing from metadata.");
            Console.WriteLine("PASS: singleton module registry has Modules static field, .cctor and InitModules.");
        }
        }

        if (typeName == "GCommon.ISingletonModule")
        {
            var names = methods.Select(method => method.Name).ToArray();
            if (names.Length != 2 || names[0] != "Init" || names[1] != "Cleanup")
                throw new InvalidOperationException("ISingletonModule interface method order is not exactly Init, Cleanup.");
            Console.WriteLine("PASS: ISingletonModule first interface method is Init; second is Cleanup.");
        }
    }



    private static void DumpMethodsNamed(LibMC2ILContext context, string methodName)
    {
        foreach (var type in context.Metadata.typeDefs)
        {
            foreach (var method in type.Methods ?? Array.Empty<Il2CppMethodDefinition>())
            {
                if (method.Name != methodName)
                    continue;

                Console.WriteLine($"METHOD_SEARCH type={type.FullName} name={method.Name} pointer=0x{method.MethodPointer:X8} static={method.IsStatic} slot={method.slot} token=0x{method.token:X8} signature={method.HumanReadableSignature}");
            }
        }
    }

    private static void DumpTypesContaining(LibMC2ILContext context, string fragment)
    {
        foreach (var type in context.Metadata.typeDefs.Where(t =>
                     t.FullName != null && t.FullName.IndexOf(fragment, StringComparison.Ordinal) >= 0))
        {
            Console.WriteLine($"NESTED_TYPE type={type.FullName} token=0x{type.Token:X8} base_type={type.BaseType} interface={((type.Attributes & TypeAttributes.Interface) != 0)} value_type={type.IsValueType} native_size={type.Size} has_cctor={type.HasCctor}");
            foreach (var method in type.Methods ?? Array.Empty<Il2CppMethodDefinition>())
            {
                Console.WriteLine($"NESTED_METHOD type={type.FullName} name={method.Name} pointer=0x{method.MethodPointer:X8} static={method.IsStatic} slot={method.slot} token=0x{method.token:X8} signature={method.HumanReadableSignature}");
            }
            foreach (var field in type.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
            {
                Console.WriteLine($"NESTED_FIELD type={type.FullName} name={field.Field.Name} field_type={field.Field.FieldType} static={((field.Attributes & FieldAttributes.Static) != 0)} offset={field.FieldOffset}");
            }
        }
    }

    private static void DumpInstanceFields(LibMC2ILContext context, string typeName)
    {
        var types = context.Metadata.typeDefs.Where(t => t.FullName == typeName).ToArray();
        if (types.Length != 1)
            throw new InvalidOperationException($"Expected one type {typeName}, got {types.Length}.");

        foreach (var field in types[0].FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
        {
            var isStatic = (field.Attributes & FieldAttributes.Static) != 0;
            if (isStatic)
                continue;

            Console.WriteLine($"INSTANCE_FIELD type={typeName} name={field.Field.Name} field_type={field.Field.FieldType} offset={field.FieldOffset}");
        }
    }

    private static void ValidateUiBaseSceneLifecycle(LibMC2ILContext context)
    {
        var types = context.Metadata.typeDefs
            .Where(type => type.FullName == "GCommon.UIBaseScene")
            .ToArray();
        if (types.Length != 1)
            throw new InvalidOperationException("Expected one GCommon.UIBaseScene type.");
        var type = types[0];
        var methods = (type.Methods ?? Array.Empty<Il2CppMethodDefinition>())
            .Select(method => method.Name)
            .ToHashSet(StringComparer.Ordinal);
        foreach (var required in new[] { ".ctor", ".cctor", "Init", "Destory", "IsDuringSceneDestroy", "OnInit", "OnDestory", "RemoveRootController" })
        {
            if (!methods.Contains(required))
                throw new InvalidOperationException($"GCommon.UIBaseScene.{required} is missing from metadata.");
        }
        var instanceField = (type.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
            .SingleOrDefault(field => field.Field.Name == "Instance" &&
                (field.Attributes & FieldAttributes.Static) != 0);
        if (instanceField == null || instanceField.FieldOffset != 8 ||
            instanceField.Field.FieldType?.ToString() != "GCommon.UIBaseScene")
            throw new InvalidOperationException("GCommon.UIBaseScene.Instance static field metadata mismatch.");
        Console.WriteLine("PASS: UIBaseScene.Instance is static offset +8; ctor/cctor/Init/Destory/OnInit/OnDestory lifecycle metadata is complete.");
    }

    private static void DumpStaticField(LibMC2ILContext context, string typeName,
        string fieldName, int expectedOffset, string expectedType)
    {
        var types = context.Metadata.typeDefs.Where(t => t.FullName == typeName).ToArray();
        if (types.Length != 1)
            throw new InvalidOperationException($"Expected one type {typeName}, got {types.Length}.");
        var type = types[0];
        var fields = (type.FieldInfos ?? Array.Empty<Il2CppFieldReflectionData>())
            .Where(f => f.Field.Name == fieldName &&
                        (f.Attributes & FieldAttributes.Static) != 0).ToArray();
        if (fields.Length != 1)
            throw new InvalidOperationException($"Expected one field {typeName}.{fieldName}, got {fields.Length}.");
        var field = fields[0];
        var actualType = field.Field.FieldType?.ToString() ?? "<null>";
        Console.WriteLine($"FIELD type={typeName} name={fieldName} field_type={actualType} offset={field.FieldOffset} has_cctor={type.HasCctor}");
        if (field.FieldOffset != expectedOffset || actualType != expectedType)
            throw new InvalidOperationException($"Static field metadata mismatch: {typeName}.{fieldName}.");
    }
}
