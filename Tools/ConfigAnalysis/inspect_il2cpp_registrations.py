#!/usr/bin/env python3
"""Read-only IL2CPP 24.x registration diagnostic for FFNOVA's APK.

Extracts the ARMv7 IL2CPP binary and metadata from the APK, maps known virtual
registration addresses through ELF PT_LOAD segments, and validates registration
counts and generic-method table indices. It does not patch binaries or metadata.
"""
from __future__ import annotations
import argparse, collections, hashlib, json, struct, zipfile
from pathlib import Path

CODE_REG_VA = 0x03F76348
METADATA_REG_VA = 0x03F76380
APK_LIB = 'lib/armeabi-v7a/libil2cpp.so'
APK_META = 'assets/bin/Data/Managed/Metadata/global-metadata.dat'

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def parse_elf32(data: bytes) -> dict:
    if data[:4] != b'\x7fELF' or data[4] != 1 or data[5] != 1:
        raise ValueError('Expected little-endian ELF32')
    e_phoff = struct.unpack_from('<I', data, 28)[0]
    e_phentsize, e_phnum = struct.unpack_from('<HH', data, 42)
    segments = []
    for i in range(e_phnum):
        p = e_phoff + i * e_phentsize
        p_type, p_offset, p_vaddr, _p_paddr, p_filesz, p_memsz, p_flags, p_align = struct.unpack_from('<IIIIIIII', data, p)
        if p_type == 1:
            segments.append({'offset':p_offset,'vaddr':p_vaddr,'filesz':p_filesz,'memsz':p_memsz,'flags':p_flags,'align':p_align})
    return {'class':data[4], 'endianness':data[5], 'machine':struct.unpack_from('<H',data,18)[0], 'entry':struct.unpack_from('<I',data,24)[0], 'segments':segments}

def va_to_offset(elf: dict, va: int) -> int:
    matches = [s for s in elf['segments'] if s['vaddr'] <= va < s['vaddr'] + s['filesz']]
    if len(matches) != 1:
        raise ValueError(f'VA 0x{va:X} resolves to {len(matches)} PT_LOAD segments')
    s = matches[0]
    return s['offset'] + va - s['vaddr']

def read_u32(data: bytes, offset: int, count: int) -> list[int]:
    if count < 0 or count > 10_000_000 or offset < 0 or offset + count*4 > len(data):
        raise ValueError(f'Invalid u32 array range off=0x{offset:X} count={count}')
    return list(struct.unpack_from('<' + 'I'*count, data, offset)) if count else []

def read_triplets(data: bytes, offset: int, count: int, limit: int = 500_000) -> list[tuple[int,int,int]]:
    if count < 0 or count > limit or offset < 0 or offset + count*12 > len(data):
        raise ValueError(f'Invalid generic table range off=0x{offset:X} count={count}')
    return [struct.unpack_from('<III', data, offset+i*12) for i in range(count)]

def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument('--apk',required=True)
    ap.add_argument('--output',required=True)
    args=ap.parse_args()
    apk=Path(args.apk)
    with zipfile.ZipFile(apk) as z:
        lib=z.read(APK_LIB); metadata=z.read(APK_META)
    elf=parse_elf32(lib)
    report={'apk':str(apk),'apk_size':apk.stat().st_size,'libil2cpp_size':len(lib),'libil2cpp_sha256':sha256(lib),'metadata_size':len(metadata),'metadata_sha256':sha256(metadata),'elf':elf}
    report['registration_addresses']={'code_registration_va':hex(CODE_REG_VA),'metadata_registration_va':hex(METADATA_REG_VA)}
    code_off=va_to_offset(elf,CODE_REG_VA)
    meta_off=va_to_offset(elf,METADATA_REG_VA)
    report['registration_raw_offsets']={'code_registration':hex(code_off),'metadata_registration':hex(meta_off)}
    # Unity 2018.4 / metadata 24.1, 32-bit native pointer layout.
    code_names=['methodPointersCount','methodPointers','reversePInvokeWrapperCount','reversePInvokeWrappers','genericMethodPointersCount','genericMethodPointers','invokerPointersCount','invokerPointers','customAttributeCount','customAttributeGeneratorListAddress','unresolvedVirtualCallCount','unresolvedVirtualCallPointers','interopDataCount','interopData']
    code_vals=read_u32(lib,code_off,len(code_names))
    code=dict(zip(code_names,code_vals))
    meta_names=['genericClassesCount','genericClasses','genericInstsCount','genericInsts','genericMethodTableCount','genericMethodTable','numTypes','typeAddressListAddress','methodSpecsCount','methodSpecs','fieldOffsetsCount','fieldOffsetListAddress','typeDefinitionsSizesCount','typeDefinitionsSizes','metadataUsagesCount','metadataUsages']
    meta_vals=read_u32(lib,meta_off,len(meta_names))
    meta=dict(zip(meta_names,meta_vals))
    report['code_registration']={k:(hex(v) if k.endswith(('Pointers','Wrappers','Address','Table','Data')) or k in ['methodPointers','genericMethodPointers','invokerPointers'] else v) for k,v in code.items()}
    report['metadata_registration']={k:(hex(v) if k in ['genericClasses','genericInsts','genericMethodTable','typeAddressListAddress','methodSpecs','fieldOffsetListAddress','typeDefinitionsSizes','metadataUsages'] else v) for k,v in meta.items()}
    # Read arrays after checking each candidate address maps to a file-backed segment.
    specs_off=va_to_offset(elf,meta['methodSpecs'])
    generic_off=va_to_offset(elf,meta['genericMethodTable'])
    specs_bytes=meta['methodSpecsCount']*12
    generic_bytes=meta['genericMethodTableCount']*12
    report['array_file_ranges']={'method_specs':{'offset':hex(specs_off),'bytes':specs_bytes},'generic_method_table':{'offset':hex(generic_off),'bytes':generic_bytes}}
    if specs_bytes > len(lib)-specs_off or generic_bytes > len(lib)-generic_off:
        raise ValueError('Registration array exceeds file-backed ELF bounds')
    specs=read_triplets(lib,specs_off,meta['methodSpecsCount'])
    generic=read_triplets(lib,generic_off,meta['genericMethodTableCount'])
    report['method_spec_validation']={
        'count':len(specs),
        'first_20':specs[:20],
        'method_definition_index_max':max((x[0] for x in specs),default=0),
        'class_generic_inst_index_max':max((x[1] for x in specs),default=0),
        'method_generic_inst_index_max':max((x[2] for x in specs),default=0),
        'method_definition_indices_outside_metadata_count':sum(x[0]>=91178 for x in specs),
    }
    g0=[x[0] for x in generic]
    g1=[x[1] for x in generic]
    g2=[x[2] for x in generic]
    bad=[(i,*x) for i,x in enumerate(generic) if x[0]>=meta['methodSpecsCount'] or x[1]>=code['genericMethodPointersCount'] or x[2]>=code['invokerPointersCount']]
    report['generic_method_table_validation']={
        'count':len(generic),
        'first_40':generic[:40],
        'first_10_as_hex':[[hex(v) for v in x] for x in generic[:10]],
        'generic_method_index_min':min(g0,default=0),'generic_method_index_max':max(g0,default=0),
        'method_pointer_index_min':min(g1,default=0),'method_pointer_index_max':max(g1,default=0),
        'invoker_index_min':min(g2,default=0),'invoker_index_max':max(g2,default=0),
        'records_with_any_out_of_range_index':len(bad),
        'first_40_out_of_range':bad[:40],
        'generic_method_index_histogram_top':collections.Counter(g0).most_common(20),
    }
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['libil2cpp_sha256','metadata_sha256','elf','registration_raw_offsets','code_registration','metadata_registration','array_file_ranges','method_spec_validation','generic_method_table_validation']},indent=2))
    print(f'JSON diagnostic: {out}')
    return 0

if __name__=='__main__':
    raise SystemExit(main())