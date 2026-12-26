using System;
using System.Collections.Generic;
using GCommon;

internal static class Program
{
    private static void Require(bool condition, string message)
    {
        if (!condition)
            throw new InvalidOperationException(message);
    }

    private static bool SequenceEquals(string[] expected)
    {
        if (ProgramEvents.Events.Count != expected.Length)
            return false;
        for (int i = 0; i < expected.Length; i++)
        {
            if (ProgramEvents.Events[i] != expected[i])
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
        ProgramProgramEvents.Events.Add("A.Init");
    }

    protected override void OnCleanup()
    {
        ProgramProgramEvents.Events.Add("A.Cleanup");
    }
}

public sealed class ModuleB : SingletonModule<ModuleB>
{
    protected override void OnInit()
    {
        ProgramProgramEvents.Events.Add("B.Init");
    }

    protected override void OnCleanup()
    {
        ProgramProgramEvents.Events.Add("B.Cleanup");
    }
}

internal static class ProgramEvents
{
    internal static readonly List<string> Events = new List<string>();

    internal static void Add(string value)
    {
        Events.Add(value);
    }
}
