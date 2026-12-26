using System;
using System.Collections.Generic;
using GCommon;

internal static class Program
{
    private static readonly List<string> Calls = new List<string>();

    private static void Main()
    {
        ModuleA a = ModuleA.instance;
        ModuleB b = ModuleB.instance;

        Assert(ReferenceEquals(a, ModuleA.instance), "ModuleA.instance must be lazy and stable.");
        Assert(ReferenceEquals(b, ModuleB.instance), "ModuleB.instance must be lazy and stable.");
        Assert(ModuleA.CtorCount == 1 && ModuleB.CtorCount == 1,
            "Each singleton module must register exactly once when first created.");

        SingletonModuleAppContext.InitModules();
        AssertSequence(new[] { "A.Init", "B.Init" }, "Modules must initialize in registration order.");

        SingletonModuleAppContext.InitModules();
        Assert(Calls.Count == 2, "Init must be idempotent until Cleanup resets the initialized flag.");

        b.ReloadMemoryIfNecessary();
        Assert(Calls.Count == 2, "Reload must do nothing until partial memory has been unloaded.");

        a.UnLoadMemoryIfNecessary();
        a.UnLoadMemoryIfNecessary();
        AssertSequence(new[] { "A.Init", "B.Init", "A.Unload", "A.Unload" },
            "Unload hook dispatch must match each explicit call.");

        a.ReloadMemoryIfNecessary();
        a.ReloadMemoryIfNecessary();
        AssertSequence(new[] { "A.Init", "B.Init", "A.Unload", "A.Unload", "A.Reload" },
            "Reload must occur once after unload and clear the unload flag.");

        SingletonModuleAppContext.CleanupModules();
        AssertSequence(new[] {
            "A.Init", "B.Init", "A.Unload", "A.Unload", "A.Reload",
            "A.Cleanup", "B.Cleanup"
        }, "Cleanup must run in registration order.");

        SingletonModuleAppContext.InitModules();
        AssertSequence(new[] {
            "A.Init", "B.Init", "A.Unload", "A.Unload", "A.Reload",
            "A.Cleanup", "B.Cleanup", "A.Init", "B.Init"
        }, "Cleanup must reset the initialized flag so modules can initialize again.");

        SingletonModuleAppContext.CleanupModules();

        Assert(ModuleA.InitCount == 2 && ModuleB.InitCount == 2,
            "Each module should initialize twice across one cleanup/reinit cycle.");
        Assert(ModuleA.CleanupCount == 2 && ModuleB.CleanupCount == 2,
            "Each module should clean up twice.");
        Assert(ModuleA.UnloadCount == 2 && ModuleA.ReloadCount == 1,
            "Partial-memory hooks should preserve their observed state behavior.");

        Console.WriteLine("PASS: GCommon singleton module lifecycle regression suite.");
        Console.WriteLine("Checks: lazy singleton creation, constructor registration, init idempotence, cleanup reset, unload/reload flags, and registration order.");
    }

    private static void Assert(bool condition, string message)
    {
        if (!condition)
            throw new InvalidOperationException("FAIL: " + message);
    }

    private static void AssertSequence(string[] expected, string message)
    {
        if (Calls.Count != expected.Length)
            throw new InvalidOperationException("FAIL: " + message + " (call count mismatch)");

        for (int i = 0; i < expected.Length; i++)
        {
            if (Calls[i] != expected[i])
                throw new InvalidOperationException(
                    "FAIL: " + message + " (index " + i + ": expected " +
                    expected[i] + ", got " + Calls[i] + ")");
        }
    }

    public sealed class ModuleA : SingletonModule<ModuleA>
    {
        public static int CtorCount;
        public static int InitCount;
        public static int CleanupCount;
        public static int UnloadCount;
        public static int ReloadCount;

        public ModuleA() { CtorCount++; }
        protected override void OnInit() { InitCount++; Calls.Add("A.Init"); }
        protected override void OnCleanup() { CleanupCount++; Calls.Add("A.Cleanup"); }
        protected override void OnUnloadMemeory() { UnloadCount++; Calls.Add("A.Unload"); }
        protected override void OnReloadMemory() { ReloadCount++; Calls.Add("A.Reload"); }
    }

    public sealed class ModuleB : SingletonModule<ModuleB>
    {
        public static int CtorCount;
        public static int InitCount;
        public static int CleanupCount;

        public ModuleB() { CtorCount++; }
        protected override void OnInit() { InitCount++; Calls.Add("B.Init"); }
        protected override void OnCleanup() { CleanupCount++; Calls.Add("B.Cleanup"); }
    }
}
