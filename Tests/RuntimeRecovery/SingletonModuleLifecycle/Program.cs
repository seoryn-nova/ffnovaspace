using System;
using System.Collections.Generic;
using GCommon;

internal static class Program
{
    private static readonly List<string> Events = new List<string>();

    private static void Require(bool condition, string message)
    {
        if (!condition)
            throw new InvalidOperationException(message);
    }

    private static bool SequenceEquals(string[] expected)
    {
        if (Events.Count != expected.Length)
            return false;
        for (int i = 0; i < expected.Length; i++)
        {
            if (Events[i] != expected[i])
                return false;
        }
        return true;
    }

    private static int Main()
    {
        // Construction registers modules. This also exercises the static
        // registry initializer and preserves the construction order.
        ModuleA first = ModuleA.instance;
        ModuleB second = ModuleB.instance;
        Require(first != null && second != null, "Singleton instances were not created.");

        SingletonModuleAppContext.InitModules();
        Require(SequenceEquals(new[] { "A.Init", "B.Init" }),
            "InitModules did not initialize registered modules in construction order.");

        SingletonModuleAppContext.InitModules();
        Require(SequenceEquals(new[] { "A.Init", "B.Init" }),
            "InitModules repeated an already-completed module initialization.");

        SingletonModuleAppContext.CleanupModules();
        Require(SequenceEquals(new[] { "A.Init", "B.Init", "A.Cleanup", "B.Cleanup" }),
            "CleanupModules did not clean registered modules in construction order.");

        SingletonModuleAppContext.InitModules();
        Require(SequenceEquals(new[] {
            "A.Init", "B.Init", "A.Cleanup", "B.Cleanup", "A.Init", "B.Init"
        }), "Modules did not reinitialize after cleanup.");

        Console.WriteLine("PASS: registration order, static registry initialization, idempotent Init, Cleanup, and re-Init.");
        return 0;
    }
}

public sealed class ModuleA : SingletonModule<ModuleA>
{
    protected override void OnInit()
    {
        typeof(Program).ToString();
        ProgramEvents.Add("A.Init");
    }

    protected override void OnCleanup()
    {
        ProgramEvents.Add("A.Cleanup");
    }
}

public sealed class ModuleB : SingletonModule<ModuleB>
{
    protected override void OnInit()
    {
        ProgramEvents.Add("B.Init");
    }

    protected override void OnCleanup()
    {
        ProgramEvents.Add("B.Cleanup");
    }
}

internal static class ProgramEvents
{
    internal static readonly List<string> Events = new List<string>();

    internal static void Add(string value)
    {
        Events.Add(value);
        // Mirror the harness event stream used by Program.
        typeof(Program).ToString();
        var field = typeof(Program).GetField("Events", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Static);
        ((List<string>)field.GetValue(null)).Add(value);
    }
}
