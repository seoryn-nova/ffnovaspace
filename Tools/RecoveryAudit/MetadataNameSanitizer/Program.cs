using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using AsmResolver.DotNet;
using AsmResolver.PE.DotNet.Metadata.Tables;

if (args.Length != 3)
{
    Console.Error.WriteLine("Usage: MetadataNameSanitizer <input.dll> <output.dll> <namespace[,namespace...]>");
    return 2;
}

var inputPath = Path.GetFullPath(args[0]);
var outputPath = Path.GetFullPath(args[1]);
var targetNamespaces = args[2]
    .Split(',', StringSplitOptions.RemoveEmptyEntries)
    .Select(value => value.Trim())
    .Where(value => value.Length != 0)
    .Distinct(StringComparer.Ordinal)
    .ToArray();
if (targetNamespaces.Length == 0)
    throw new ArgumentException("At least one target namespace is required.", nameof(args));
var targetNamespaceSet = new HashSet<string>(targetNamespaces, StringComparer.Ordinal);
var targetNamespaceLabel = string.Join(",", targetNamespaces);
if (!File.Exists(inputPath))
    throw new FileNotFoundException("Input managed assembly was not found.", inputPath);
if (string.Equals(inputPath, outputPath, StringComparison.OrdinalIgnoreCase))
    throw new InvalidOperationException("Refusing to overwrite the original recovered Assembly-CSharp.dll.");

Directory.CreateDirectory(Path.GetDirectoryName(outputPath)!);
var inputHash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(inputPath)));

var module = ModuleDefinition.FromFile(inputPath, createRuntimeContext: false);
var allTypes = module.GetAllTypes().ToArray();
var targetTypes = allTypes
    .Where(type => targetNamespaceSet.Contains(type.Namespace?.ToString() ?? string.Empty))
    .ToArray();

if (targetTypes.Length == 0)
    throw new InvalidDataException($"No top-level or nested types were found in target namespaces '{targetNamespaceLabel}'.");

static bool IsCSharpIdentifier(string value)
{
    if (string.IsNullOrEmpty(value))
        return false;

    static bool IsStart(char c) => c == '_' || c is >= 'A' and <= 'Z' || c is >= 'a' and <= 'z';
    static bool IsPart(char c) => IsStart(c) || c is >= '0' and <= '9';
    return IsStart(value[0]) && value.Skip(1).All(IsPart);
}

static string MakeSafeIdentifier(string prefix, string original)
{
    var builder = new StringBuilder(prefix);
    foreach (var character in original)
    {
        if (character == '_' || character is >= 'A' and <= 'Z'
            || character is >= 'a' and <= 'z'
            || character is >= '0' and <= '9')
        {
            builder.Append(character);
        }
        else
        {
            builder.Append("_u");
            builder.Append(((int)character).ToString("X4"));
            builder.Append('_');
        }
    }

    return builder.ToString();
}

var typeRenames = new Dictionary<string, string>(StringComparer.Ordinal);
var typeNameChanges = new List<object>();
var fieldRenames = new Dictionary<(string Owner, string Name), string>();
var methodRenames = new Dictionary<(string Owner, string Name), string>();
var memberNameChanges = new List<object>();

// First collect the complete name map without changing TypeDef/TypeRef owners.
// References must be matched while their original metadata identities are intact.
foreach (var type in targetTypes)
{
    var owner = type.FullName;
    var oldTypeName = type.Name?.ToString() ?? string.Empty;
    if (!IsCSharpIdentifier(oldTypeName))
    {
        var safeTypeName = MakeSafeIdentifier("ObfType_", oldTypeName);
        typeRenames[owner] = safeTypeName;
        typeNameChanges.Add(new { original = owner, sanitized = $"{targetNamespace}.{safeTypeName}" });
    }

    foreach (var field in type.Fields)
    {
        var oldName = field.Name?.ToString() ?? string.Empty;
        if (!IsCSharpIdentifier(oldName))
        {
            var safeName = MakeSafeIdentifier("ObfField_", oldName);
            fieldRenames[(owner, oldName)] = safeName;
            memberNameChanges.Add(new { owner, kind = "field", original = oldName, sanitized = safeName });
        }
    }

    foreach (var method in type.Methods)
    {
        var oldName = method.Name?.ToString() ?? string.Empty;
        // Preserve CLR constructor semantics; ILSpy maps these metadata names to C# constructors.
        if (oldName is ".ctor" or ".cctor" || IsCSharpIdentifier(oldName))
            continue;

        var safeName = MakeSafeIdentifier("ObfMethod_", oldName);
        methodRenames[(owner, oldName)] = safeName;
        memberNameChanges.Add(new { owner, kind = "method", original = oldName, sanitized = safeName });
    }
}

if (typeNameChanges.Count == 0 && memberNameChanges.Count == 0)
    throw new InvalidDataException($"Target namespaces '{targetNamespaceLabel}' contained no invalid type or member identifiers to sanitize.");

// Rename MemberRefs while DeclaringType still exposes its original full name.
foreach (var memberReference in module.EnumerateTableMembers<MemberReference>(TableIndex.MemberRef))
{
    var owner = memberReference.DeclaringType?.FullName;
    if (owner is null || memberReference.Name is null)
        continue;

    var oldName = memberReference.Name.ToString();
    var map = memberReference.IsField ? fieldRenames : methodRenames;
    if (map.TryGetValue((owner, oldName), out var safeName))
        memberReference.Name = safeName;
}

// Retarget TypeRef names to the TypeDef aliases. The namespace is unchanged.
foreach (var typeReference in module.EnumerateTableMembers<TypeReference>(TableIndex.TypeRef))
{
    if (typeReference.Name is null)
        continue;

    if (typeRenames.TryGetValue(typeReference.FullName, out var safeName))
        typeReference.Name = safeName;
}

// Definitions are renamed last so every metadata reference above is matched against the original owner name.
foreach (var type in targetTypes)
{
    var owner = type.FullName;
    if (typeRenames.TryGetValue(owner, out var safeTypeName))
        type.Name = safeTypeName;

    foreach (var field in type.Fields)
    {
        var oldName = field.Name?.ToString() ?? string.Empty;
        if (fieldRenames.TryGetValue((owner, oldName), out var safeName))
            field.Name = safeName;
    }

    foreach (var method in type.Methods)
    {
        var oldName = method.Name?.ToString() ?? string.Empty;
        if (methodRenames.TryGetValue((owner, oldName), out var safeName))
            method.Name = safeName;
    }
}

module.Write(outputPath);

// Re-open the rewritten copy and fail closed if any illegal identifier remains
// on a type or member in the selected namespace.
var verified = ModuleDefinition.FromFile(outputPath, createRuntimeContext: false);
var remaining = verified.GetAllTypes()
    .Where(type => targetNamespaceSet.Contains(type.Namespace?.ToString() ?? string.Empty))
    .SelectMany(type =>
        new[] { $"{type.FullName} [type]" }
            .Where(_ => !IsCSharpIdentifier(type.Name?.ToString() ?? string.Empty))
            .Concat(type.Fields
                .Where(field => !IsCSharpIdentifier(field.Name?.ToString() ?? string.Empty))
                .Select(field => $"{type.FullName}::{field.Name} [field]"))
            .Concat(type.Methods
                .Where(method => method.Name?.ToString() is not (".ctor" or ".cctor")
                    && !IsCSharpIdentifier(method.Name?.ToString() ?? string.Empty))
                .Select(method => $"{type.FullName}::{method.Name} [method]")))
    .ToArray();

if (remaining.Length != 0)
    throw new InvalidDataException("Invalid metadata identifiers remain after sanitization:\n" + string.Join("\n", remaining));

var outputHash = Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(outputPath)));
var report = new
{
    input = inputPath,
    inputSha256 = inputHash,
    output = outputPath,
    outputSha256 = outputHash,
    targetNamespace = targetNamespaceLabel,
    targetNamespaces,
    typeRenames,
    memberNameChanges,
    typeCount = targetTypes.Length,
    sanitizedTypeCount = typeNameChanges.Count,
    sanitizedMemberCount = memberNameChanges.Count,
    verifiedInvalidIdentifiersRemaining = remaining.Length
};
var mapPath = outputPath + ".names.json";
File.WriteAllText(mapPath, JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(report));
return 0;
