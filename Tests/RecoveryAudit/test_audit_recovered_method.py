import sys
import tempfile
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Tools" / "RecoveryAudit"))

from audit_recovered_method import (
    audit, extract_method_bodies, extract_raw_il_method, find_type_files,
    sanitize_ilspy_obfuscated_identifiers,
    PRELOAD_MOVE_NEXT_NATIVE_INSTRUCTIONS,
)


class NestedRecoveredMethodTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "COW.COWGameEntry.decompiled.cs"
        self.source_file.write_text(
            """using System;

namespace COW
{
    public class COWGameEntry
    {
        private sealed class <EnterFrontEndGame>c__AnonStorey0
        {
            public <EnterFrontEndGame>c__AnonStorey0()
            {
                scene = default;
            }

            internal void <>m__0()
            {
                SceneManager.LoadScene(scene);
            }
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_nested_il2cpp_type_resolves_to_csharp_local_name(self):
        files = find_type_files(
            self.source_dir,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0",
        )
        self.assertEqual([self.source_file], files)

    def test_compiler_generated_callback_name_is_extractable(self):
        source = self.source_file.read_text(encoding="utf-8")
        matches = extract_method_bodies(source, "<>m__0")
        self.assertEqual(1, len(matches))
        self.assertIn("internal void <>m__0()", matches[0][0])
        self.assertIn("SceneManager.LoadScene(scene)", matches[0][1])

    def test_nested_method_audit_finds_the_exact_callback(self):
        report = audit(
            self.source_dir,
            "COW.COWGameEntry+<EnterFrontEndGame>c__AnonStorey0::<>m__0",
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"])
        self.assertEqual(1, report["method_match_count"])

    def test_nested_constructor_name_is_extractable(self):
        source = self.source_file.read_text(encoding="utf-8")
        matches = extract_method_bodies(source, "<EnterFrontEndGame>c__AnonStorey0")
        self.assertEqual(1, len(matches))
        self.assertIn("public <EnterFrontEndGame>c__AnonStorey0()", matches[0][0])



class OverloadSignatureSelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.ResourceManager.decompiled.cs"
        self.source_file.write_text(
            """namespace GCommon
{
    public class ResourceManager
    {
        public unsafe bool Init(bool useAssetBundle, string[] dontDestoryResources = null)
        {
            return true;
        }

        private void Init(string path, int option)
        {
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_signature_filter_selects_the_requested_overload(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::Init",
            "bool Init(bool useAssetBundle, string[] dontDestoryResources = null)",
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual(2, report["candidate_method_match_count"])
        self.assertIn("bool Init(bool useAssetBundle", report["methods"][0]["signature"])

    def test_signature_filter_does_not_hide_missing_method(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::MissingMethod",
            "MissingMethod(bool useAssetBundle)",
        )
        self.assertEqual("NO_SOURCE", report["quality"])
        self.assertEqual(0, report["method_match_count"])

    def test_signature_filter_reports_no_match_instead_of_ambiguous_pass(self):
        report = audit(
            self.source_dir,
            "GCommon.ResourceManager::Init",
            "Init(float missing)",
        )
        self.assertEqual("NO_SIGNATURE_MATCH", report["quality"])
        self.assertEqual(0, report["method_match_count"])
        self.assertEqual(2, report["candidate_method_match_count"])
        self.assertEqual(2, len(report["candidate_signatures"]))


class ConstructorNameMappingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.UIBaseScene.decompiled.cs"
        self.source_file.write_text(
            """namespace GCommon
{
    public class UIBaseScene
    {
        public unsafe UIBaseScene()
        {
            m_RootControllers = new System.Collections.Generic.List<UIBaseController>();
        }

        static UIBaseScene()
        {
        }
    }
}
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_instance_constructor_selector_maps_to_csharp_constructor_name(self):
        report = audit(self.source_dir, "GCommon.UIBaseScene::.ctor")
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"], repr(report))
        self.assertIn("UIBaseScene()", report["methods"][0]["signature"])

    def test_static_constructor_selector_maps_to_csharp_type_initializer(self):
        report = audit(self.source_dir, "GCommon.UIBaseScene::.cctor")
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(1, report["method_match_count"], repr(report))
        self.assertIn("static UIBaseScene()", report["methods"][0]["signature"])




class RawIlFieldAddressValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.GameEngine.decompiled.cs"
        self.raw_il_file = self.root / "GCommon.GameEngine.raw.il"
        self.source_file.write_text(
            """namespace GCommon
{
    public class GameEngine
    {
        private sealed class <LoadPreloadResource>c__Iterator2
        {
            public unsafe bool MoveNext()
            {
                ref bool havePreloaded = ref *(bool*)((int)this + 44);
                ref UnityEngine.Object loaded = ref *(UnityEngine.Object*)((int)this + 48);
                return havePreloaded && loaded != null;
            }
        }
    }
}
""",
            encoding="utf-8",
        )
        self.raw_il_file.write_text(
            """// method listing
.method public hidebysig instance bool MoveNext() cil managed
{
    IL_0000: ldarg.0
    IL_0001: ldflda bool GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<have_preloaded>__2'
    IL_0006: pop
    IL_0007: ldarg.0
    IL_0008: ldflda class [UnityEngine.CoreModule]UnityEngine.Object GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<loaded>__2'
    IL_000d: pop
} // end of method '<LoadPreloadResource>c__Iterator2'::MoveNext
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_matching_ldflda_proves_ref_field_addresses_are_not_raw_dereferences(self):
        report = audit(
            self.source_dir,
            "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext",
            raw_il_file=self.raw_il_file,
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(2, report["counts"]["validated_managed_field_address_refs"])
        self.assertEqual(0, report["counts"]["raw_pointer_dereferences"])
        self.assertEqual("method_matched", report["raw_il_validation"])

    def test_unmatched_typed_pointer_read_remains_blocking(self):
        source = self.source_file.read_text(encoding="utf-8")
        source = source.replace(
            "return havePreloaded && loaded != null;",
            "uint nativeWord = *(uint*)((int)this + 416);\\n                return havePreloaded && loaded != null && nativeWord != 0;",
        )
        self.source_file.write_text(source, encoding="utf-8")
        report = audit(
            self.source_dir,
            "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext",
            raw_il_file=self.raw_il_file,
        )
        self.assertEqual("BLOCKED", report["quality"])
        self.assertEqual(2, report["counts"]["validated_managed_field_address_refs"])
        self.assertEqual(1, report["counts"]["raw_pointer_dereferences"])



class NativeIteratorFieldAddressValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.GameEngine.decompiled.cs"
        self.raw_il_file = self.root / "GCommon.GameEngine.raw.il"
        self.native_file = self.root / "LoadPreloadResource.MoveNext.bin"
        self.source_file.write_text(
            """namespace GCommon
{
    public class GameEngine
    {
        private sealed class <LoadPreloadResource>c__Iterator2
        {
            public unsafe bool MoveNext()
            {
                ref UnityEngine.Object reference = ref *(UnityEngine.Object*)((int)this + 48);
                ref bool reference2 = ref *(bool*)((int)(ref reference) + -4);
                ref UnityEngine.Object reference3 = ref *(UnityEngine.Object*)((int)this + 68);
                ref bool reference4 = ref *(bool*)((int)(ref reference3) + -4);
                return reference != null || reference2 || reference3 != null || reference4;
            }
        }
    }
}
""",
            encoding="utf-8",
        )
        self.raw_il_file.write_text(
            """// exact original iterator MoveNext
.method public hidebysig instance bool MoveNext() cil managed
{
    IL_0001: ldflda bool GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<have_preloaded>__4'
    IL_0002: ldflda class [UnityEngine.CoreModule]UnityEngine.Object GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<loaded>__4'
    IL_0003: callvirt instance void GCommon.ResourceManager::GetPreloadResouce(valuetype GCommon.ResourceID, bool&, class [UnityEngine.CoreModule]UnityEngine.Object&)
    IL_0004: ldflda bool GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<have_preloaded>__2'
    IL_0005: ldflda class [UnityEngine.CoreModule]UnityEngine.Object GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<loaded>__2'
    IL_0006: callvirt instance void GCommon.ResourceManager::GetPreloadResouce(valuetype GCommon.ResourceID, bool&, class [UnityEngine.CoreModule]UnityEngine.Object&)
} // end of method '<LoadPreloadResource>c__Iterator2'::MoveNext
""",
            encoding="utf-8",
        )
        code = bytearray(1948)
        for offset, instruction in PRELOAD_MOVE_NEXT_NATIVE_INSTRUCTIONS.items():
            code[offset:offset + 4] = bytes.fromhex(instruction)
        self.native_file.write_bytes(code)
        self.expected_sha256 = hashlib.sha256(code).hexdigest()

    def tearDown(self):
        self.temp.cleanup()

    def test_native_callsite_layout_proves_all_four_ref_field_addresses(self):
        report = audit(
            self.source_dir,
            "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext",
            raw_il_file=self.raw_il_file,
            native_method_binary=self.native_file,
            expected_native_sha256=self.expected_sha256,
        )
        self.assertEqual("CLEAR_STATIC_SCREEN", report["quality"], repr(report))
        self.assertEqual(4, report["counts"]["validated_managed_field_address_refs"])
        self.assertEqual(0, report["counts"]["raw_pointer_dereferences"])
        proof = report["native_field_address_proof"]
        self.assertEqual(4, proof["validated_references"])
        self.assertEqual("0x01F87E58", proof["callee_address"])

    def test_wrong_native_instruction_keeps_pointer_dereferences_blocked(self):
        code = bytearray(self.native_file.read_bytes())
        code[0x348] ^= 0x01
        self.native_file.write_bytes(code)
        self.expected_sha256 = hashlib.sha256(code).hexdigest()
        report = audit(
            self.source_dir,
            "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext",
            raw_il_file=self.raw_il_file,
            native_method_binary=self.native_file,
            expected_native_sha256=self.expected_sha256,
        )
        self.assertEqual("BLOCKED", report["quality"], repr(report))
        self.assertEqual(0, report["counts"]["validated_managed_field_address_refs"])
        self.assertEqual(4, report["counts"]["raw_pointer_dereferences"])

 
class RawIlOverloadSelectionTests(unittest.TestCase):
    def test_signature_selects_matching_parsecsv_raw_il_overload(self):
        raw_il = """
.method public hidebysig instance void ParseCSV<T, P>(class [mscorlib]System.IO.TextReader reader, class [mscorlib]System.Collections.Generic.ICollection<!!1> result) cil managed
{
    IL_0000: ldarg.1
    IL_0001: callvirt instance string [mscorlib]System.IO.TextReader::ReadLine()
    IL_0006: pop
    IL_0007: ret
} // end of method ConfigDataManager::ParseCSV

.method public hidebysig instance void ParseCSV<T>(class [mscorlib]System.IO.TextReader reader, class [mscorlib]System.Collections.Generic.IDictionary<uint32, !!0> result) cil managed
{
    IL_0000: ldarg.2
    IL_0001: callvirt instance int32 class [mscorlib]System.Collections.Generic.IDictionary<uint32, !!0>::get_Count()
    IL_0006: pop
    IL_0007: ret
} // end of method ConfigDataManager::ParseCSV
"""
        collection = extract_raw_il_method(
            raw_il,
            "GCommon.ConfigDataManager",
            "ParseCSV",
            "void ParseCSV<T, P>(TextReader reader, ICollection<P> result)",
        )
        dictionary = extract_raw_il_method(
            raw_il,
            "GCommon.ConfigDataManager",
            "ParseCSV",
            "void ParseCSV<T>(TextReader reader, IDictionary<uint, T> result)",
        )
        self.assertIsNotNone(collection)
        self.assertIn("ICollection", collection)
        self.assertIn("ReadLine", collection)
        self.assertNotIn("get_Count", collection)
        self.assertIsNotNone(dictionary)
        self.assertIn("IDictionary", dictionary)
        self.assertIn("get_Count", dictionary)
        self.assertNotIn("ReadLine", dictionary)

    def test_parameter_count_prevents_one_parameter_overload_matching_two_parameter_method(self):
        raw_il = """
.method public hidebysig instance class [mscorlib]System.Collections.Generic.List<!!0> ParseCSV<T>(class [mscorlib]System.IO.TextReader csvText) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::ParseCSV

.method public hidebysig instance void ParseCSV<T, P>(class [mscorlib]System.IO.TextReader reader, class [mscorlib]System.Collections.Generic.ICollection<!!1> result) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::ParseCSV
"""
        selected = extract_raw_il_method(
            raw_il,
            "GCommon.ConfigDataManager",
            "ParseCSV",
            "List<T> ParseCSV<T>(TextReader csvText)",
        )
        self.assertIsNotNone(selected)
        self.assertIn("System.Collections.Generic.List", selected)
        self.assertNotIn("ICollection", selected)

    def test_ambiguous_raw_il_overloads_remain_unmatched_without_signature(self):
        raw_il = """
.method public hidebysig instance void ParseCSV(class [mscorlib]System.IO.TextReader reader, class [mscorlib]System.Collections.Generic.ICollection<object> result) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::ParseCSV

.method public hidebysig instance void ParseCSV(class [mscorlib]System.IO.TextReader reader, class [mscorlib]System.Collections.Generic.IDictionary<uint32, object> result) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::ParseCSV
"""
        self.assertIsNone(extract_raw_il_method(
            raw_il, "GCommon.ConfigDataManager", "ParseCSV"
        ))




class InterpolatedStringSanitizerTests(unittest.TestCase):
    def test_interpolation_closing_brace_is_not_sanitized_as_an_obfuscated_token(self):
        source = """namespace GCommon
{
    public class ConfigDataManager
    {
        private unsafe string GetDataItemKey<T>(string pKey)
        {
            uint num = *(uint*)null;
            return $"{GetDataListsKey<T>()}|{pKey}";
        }

        public static List<T> ParseCSV<T>(string csvText)
        {
            return new List<T>();
        }
    }
}
"""
        sanitized = sanitize_ilspy_obfuscated_identifiers(source)
        self.assertIn('return $"{GetDataListsKey<T>()}|{pKey}";', sanitized)
        matches = extract_method_bodies(sanitized, "GetDataItemKey")
        self.assertEqual(1, len(matches))
        self.assertIn("GetDataListsKey<T>()", matches[0][1])
        self.assertNotIn("ParseCSV", matches[0][1])
        self.assertNotIn("__OBFUSCATED_IDENTIFIER__", matches[0][1])

    def test_obfuscated_code_tokens_are_still_replaced_outside_literals(self):
        source = """class C
{
    void M()
    {
        List<~badType> values = badMember}\\u0082;
        string literal = "do not change ~badType or pKey}";
    }
}
"""
        sanitized = sanitize_ilspy_obfuscated_identifiers(source)
        self.assertGreaterEqual(sanitized.count("__OBFUSCATED_IDENTIFIER__"), 2)
        self.assertIn('"do not change ~badType or pKey}"', sanitized)




class EscapedObfuscatedIdentifierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "message.kMHI_CZ.decompiled.cs"
        self.raw_il_file = self.root / "message.kMHI-CZ.raw.il"
        self.source_file.write_text(
            """namespace message
{
    internal class kMHI\\u007fCZ : UDPClientMessageBase
    {
        public override void Recycle()
        {
            List<~\\u007fhV~\\u0081d> items = NsULK}\\u0082;
            UDPMessagePool<~\\u007fhV~\\u0081d> pool = MBWAtq\\u0080.pcy`c{[;
            pool.Put(items.get_Item(0));
        }
    }
}
""",
            encoding="utf-8",
        )
        self.raw_il_file.write_text(
            """.method public hidebysig virtual instance void Recycle() cil managed
{
    IL_0000: ret
} // end of method 'kMHI\\u007fCZ'::Recycle
""",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_unicode_escaped_type_and_raw_il_selector_are_matched(self):
        selector = "message.kMHI\x7fCZ::Recycle"
        files = find_type_files(self.source_dir, "message.kMHI\x7fCZ")
        self.assertEqual([self.source_file], files)

        report = audit(
            self.source_dir,
            selector,
            raw_il_file=self.raw_il_file,
        )

        self.assertEqual("BLOCKED", report["quality"], repr(report))
        self.assertEqual(1, report["file_count"])
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual("method_matched", report["raw_il_validation"])
        self.assertGreater(
            report["counts"]["unresolved_obfuscated_identifiers"], 0
        )
        self.assertTrue(any(
            "Method body exists" in reason
            for reason in report["blocking_reasons"]
        ))


if __name__ == "__main__":
    unittest.main()



class RawIlFieldIdentityValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "GCommon.GameEngine.decompiled.cs"
        self.raw_il_file = self.root / "GCommon.GameEngine.raw.il"

    def tearDown(self):
        self.temp.cleanup()

    def test_same_typed_but_differently_named_field_does_not_validate_pointer(self):
        self.source_file.write_text(
            """namespace GCommon
{
    public class GameEngine
    {
        private sealed class <LoadPreloadResource>c__Iterator2
        {
            public unsafe bool MoveNext()
            {
                ref bool unrelatedFlag = ref *(bool*)((int)this + 44);
                return unrelatedFlag;
            }
        }
    }
}
""",
            encoding="utf-8",
        )
        self.raw_il_file.write_text(
            """.method public hidebysig instance bool MoveNext() cil managed
{
    IL_0000: ldarg.0
    IL_0001: ldflda bool GCommon.GameEngine/'<LoadPreloadResource>c__Iterator2'::'<have_preloaded>__2'
    IL_0006: pop
} // end of method '<LoadPreloadResource>c__Iterator2'::MoveNext
""",
            encoding="utf-8",
        )

        report = audit(
            self.source_dir,
            "GCommon.GameEngine+<LoadPreloadResource>c__Iterator2::MoveNext",
            raw_il_file=self.raw_il_file,
        )
        self.assertEqual("BLOCKED", report["quality"], repr(report))
        self.assertEqual(0, report["counts"]["validated_managed_field_address_refs"])
        self.assertEqual(1, report["counts"]["raw_pointer_dereferences"])


class GenericConstraintRawIlSignatureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()
        self.source_file = self.source_dir / "COW.GameStartup.decompiled.cs"
        self.raw_il_file = self.root / "COW_GameStartup.raw.il"

    def tearDown(self):
        self.temp.cleanup()

    def test_generic_constraint_parentheses_do_not_hide_raw_il_method(self):
        self.source_file.write_text(
            """namespace COW
{
    public class GameStartup
    {
        private unsafe T CreateUI<T>(Transform root, string path)
            where T : UIBaseController
        {
            uint value = *(uint*)((byte*)root + 32);
            return default;
        }

        private UIBaseController CreateUI(Transform root, string path, Type classType)
        {
            return null;
        }
    }
}
""",
            encoding="utf-8",
        )
        self.raw_il_file.write_text(
            """.method private hidebysig
    instance !!T CreateUI<(GCommon.UIBaseController) T> (
        class [UnityEngine.CoreModule]UnityEngine.Transform root,
        string path
    ) cil managed
{
    IL_0000: ldarg.0
    IL_0001: ret
} // end of method GameStartup::CreateUI

.method private hidebysig
    instance class GCommon.UIBaseController CreateUI (
        class [UnityEngine.CoreModule]UnityEngine.Transform root,
        string path,
        class [mscorlib]System.Type classType
    ) cil managed
{
    IL_0000: ldnull
    IL_0001: ret
} // end of method GameStartup::CreateUI
""",
            encoding="utf-8",
        )

        report = audit(
            self.source_dir,
            "COW.GameStartup::CreateUI",
            "T CreateUI<T>(Transform root, string path)",
            self.raw_il_file,
        )

        self.assertEqual(1, report["method_match_count"])
        self.assertEqual(2, report["candidate_method_match_count"])
        self.assertEqual("method_matched", report["raw_il_validation"])
        self.assertEqual(1, report["counts"]["raw_pointer_dereferences"])


class GenericParameterAndZeroArgumentRawIlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_dir = self.root / "decompiled"
        self.source_dir.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def test_generic_parameter_name_is_not_required_in_raw_il_header(self):
        (self.source_dir / "GCommon.UIEasyList.decompiled.cs").write_text(
            """namespace GCommon
{
    public class UIEasyList
    {
        public unsafe void RefreshEasyListView<DataType>(
            List<DataType> dataList, int columns = 1, float itemWidth = 0f,
            float itemHeight = 0f, int defaultScrollIndex = 0, bool resetScroll = true)
        {
            uint value = *(uint*)null;
        }
    }
}
""",
            encoding="utf-8",
        )
        raw_il = self.root / "GCommon_UIEasyList.raw.il"
        raw_il.write_text(
            """.method public hidebysig instance void RefreshEasyListView<!!0> (
                class [mscorlib]System.Collections.Generic.List\u00601<!!0> dataList,
                int32 columns, float32 itemWidth, float32 itemHeight,
                int32 defaultScrollIndex, bool resetScroll
            ) cil managed
{
    IL_0000: ret
} // end of method UIEasyList::RefreshEasyListView
""",
            encoding="utf-8",
        )

        signature = (
            "void RefreshEasyListView<DataType>(List<DataType> dataList, int columns = 1, "
            "float itemWidth = 0f, float itemHeight = 0f, int defaultScrollIndex = 0, "
            "bool resetScroll = true)"
        )
        selected = extract_raw_il_method(
            raw_il.read_text(encoding="utf-8"),
            "GCommon.UIEasyList",
            "RefreshEasyListView",
            signature,
        )
        self.assertIsNotNone(selected, "generic parameter names must map to raw IL !!0")

        # Keep C# source declaration selection separate from raw IL generic
        # parameter matching; the latter is the behavior under test above.
        report = audit(
            self.source_dir,
            "GCommon.UIEasyList::RefreshEasyListView",
            raw_il_file=raw_il,
        )
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual("method_matched", report["raw_il_validation"])

    def test_zero_argument_method_matches_exact_zero_argument_raw_il(self):
        (self.source_dir / "COW.UIFrontEndScene.decompiled.cs").write_text(
            """namespace COW
{
    public class UIFrontEndScene
    {
        public unsafe void Show()
        {
            uint value = *(uint*)null;
        }
    }
}
""",
            encoding="utf-8",
        )
        raw_il = self.root / "COW_UIFrontEndScene.raw.il"
        raw_il.write_text(
            """.method public hidebysig instance void Show() cil managed
{
    IL_0000: ret
} // end of method UIFrontEndScene::Show
""",
            encoding="utf-8",
        )

        report = audit(
            self.source_dir,
            "COW.UIFrontEndScene::Show",
            "void Show()",
            raw_il,
        )
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual("method_matched", report["raw_il_validation"])

    def test_object_array_overload_matches_raw_il_array_parameter(self):
        (self.source_dir / "COW.UIFrontEndScene.decompiled.cs").write_text(
            """namespace COW
{
    public class UIFrontEndScene
    {
        private unsafe void OpenFriendWindow(object[] data)
        {
            uint value = *(uint*)null;
        }
    }
}
""",
            encoding="utf-8",
        )
        raw_il = self.root / "COW_UIFrontEndScene.raw.il"
        raw_il.write_text(
            """.method private hidebysig instance void OpenFriendWindow(object[] data) cil managed
{
    IL_0000: ret
} // end of method UIFrontEndScene::OpenFriendWindow
""",
            encoding="utf-8",
        )

        report = audit(
            self.source_dir,
            "COW.UIFrontEndScene::OpenFriendWindow",
            "void OpenFriendWindow(object[] data)",
            raw_il,
        )
        self.assertEqual(1, report["method_match_count"])
        self.assertEqual("method_matched", report["raw_il_validation"])


class ExactRawIlEndMarkerTests(unittest.TestCase):
    def test_loadcsv_does_not_match_loadcsv_prefix_variants(self):
        raw = """.method public hidebysig instance class List<!!T> LoadCSVNoCache<T>(valuetype GCommon.ResourceID resID) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::LoadCSVNoCache

.method public hidebysig instance void LoadCSVCapSize<T>(valuetype GCommon.ResourceID resID) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::LoadCSVCapSize

.method public hidebysig instance class List<!!T> LoadCSVNoCache<T>(valuetype GCommon.ResourceID resID) cil managed
{
    IL_0000: ret
} // end of method ConfigDataManager::LoadCSV
"""
        selected = extract_raw_il_method(
            raw,
            "GCommon.ConfigDataManager",
            "LoadCSV",
            "void LoadCSV<T>(ResourceID resID)",
        )
        self.assertIsNotNone(selected)
        self.assertIn("end of method ConfigDataManager::LoadCSV", selected)
        self.assertNotIn("end of method ConfigDataManager::LoadCSVNoCache", selected)

    def test_openfriendwindow_does_not_match_reunion_or_relationship_suffixes(self):
        raw = """.method private hidebysig instance void OpenFriendWindow(object[] data) cil managed
{
    IL_0000: ret
} // end of method UIFrontEndScene::OpenFriendWindow

.method private hidebysig instance void OpenFriendWindow_Reunion(object[] data) cil managed
{
    IL_0000: ret
} // end of method UIFrontEndScene::OpenFriendWindow_Reunion

.method private hidebysig instance void OpenFriendWindow_Relationship(object[] data) cil managed
{
    IL_0000: ret
} // end of method UIFrontEndScene::OpenFriendWindow_Relationship
"""
        selected = extract_raw_il_method(
            raw,
            "COW.UIFrontEndScene",
            "OpenFriendWindow",
            "void OpenFriendWindow(object[] data)",
        )
        self.assertIsNotNone(selected)
        self.assertIn("end of method UIFrontEndScene::OpenFriendWindow", selected)
        self.assertNotIn("OpenFriendWindow_Reunion", selected)
        self.assertNotIn("OpenFriendWindow_Relationship", selected)

    def test_start_does_not_match_startgame_or_startlauncher(self):
        raw = """.method public hidebysig instance void Start() cil managed
{
    IL_0000: ret
} // end of method GameStartup::Start

.method public hidebysig instance void StartGame() cil managed
{
    IL_0000: ret
} // end of method GameStartup::StartGame

.method public hidebysig instance void StartLauncher() cil managed
{
    IL_0000: ret
} // end of method GameStartup::StartLauncher
"""
        selected = extract_raw_il_method(
            raw,
            "COW.GameStartup",
            "Start",
            "void Start()",
        )
        self.assertIsNotNone(selected)
        self.assertIn("end of method GameStartup::Start\n", selected)
        self.assertNotIn("StartGame", selected)
        self.assertNotIn("StartLauncher", selected)
