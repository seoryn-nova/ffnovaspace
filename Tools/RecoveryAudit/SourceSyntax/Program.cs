using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

if (args.Length != 1)
{
    Console.Error.WriteLine("Usage: SourceSyntaxCheck <source-root>");
    return 2;
}

var root = Path.GetFullPath(args[0]);
if (!Directory.Exists(root))
{
    Console.Error.WriteLine("Source directory not found: " + root);
    return 2;
}

var files = Directory.GetFiles(root, "*.cs", SearchOption.AllDirectories)
    .OrderBy(path => path, StringComparer.Ordinal)
    .ToArray();

var options = new CSharpParseOptions(LanguageVersion.CSharp7_3);
var errors = new List<(string File, Diagnostic Diagnostic)>();
long totalBytes = 0;

foreach (var file in files)
{
    var source = File.ReadAllText(file);
    totalBytes += new FileInfo(file).Length;
    var syntax = CSharpSyntaxTree.ParseText(source, options, file);
    foreach (var diagnostic in syntax.GetDiagnostics())
    {
        if (diagnostic.Severity == DiagnosticSeverity.Error)
            errors.Add((Path.GetRelativePath(root, file), diagnostic));
    }
}

Console.WriteLine("C# source files: " + files.Length);
Console.WriteLine("Total source bytes: " + totalBytes);
Console.WriteLine("C# language version: 7.3");
Console.WriteLine("Syntax errors: " + errors.Count);

foreach (var issue in errors)
    Console.WriteLine(issue.File + ": " + issue.Diagnostic);

if (errors.Count != 0)
    return 1;

Console.WriteLine("PASS: every C# source file parses as C# 7.3.");
return 0;
