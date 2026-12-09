#!/usr/bin/env python3
"""Compare exported Eagle XML to the source KiCad board and schematic netlist.
Run with KiCad Python. This is a connectivity audit, NOT geometry/DRC approval.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def group_counter(groups):
    return Counter(frozenset(v) for v in groups if len(set(v))>1)
def printable(groups):
    return [sorted([list(x) for x in group]) for group in groups.elements()]
def compare(expected,actual):
    return {"ok":expected==actual,"missing":printable(expected-actual),
            "extra":printable(actual-expected)}
def kicad_board(path):
    import pcbnew as p
    board=p.LoadBoard(str(path))
    if board is None: raise RuntimeError("Cannot load source panel")
    groups=defaultdict(set); pads=set(); refs=set()
    for fp in board.GetFootprints():
        ref=fp.GetReference()
        for pad in fp.Pads():
            number=pad.GetNumber()
            if not number: continue
            node=(ref,number); refs.add(ref); pads.add(node)
            if pad.GetNetCode()>0: groups[pad.GetNetCode()].add(node)
    tracks=list(board.GetTracks())
    return refs,pads,group_counter(groups.values()),{
        "footprints":len(list(board.GetFootprints())),"tracks_and_vias":len(tracks),
        "vias":sum(isinstance(t,p.PCB_VIA) for t in tracks),
        "zones":len(list(board.Zones())),
        "edge_cuts_drawings":sum(x.GetLayer()==p.Edge_Cuts for x in board.GetDrawings())}
def eagle_root(path,kind):
    root=ET.parse(path).getroot()
    if root.tag!="eagle" or root.find("./drawing/"+kind) is None:
        raise ValueError(f"{path} is not Eagle XML {kind}")
    return root,root.find("./drawing/"+kind)
def eagle_board(path):
    root,b=eagle_root(path,"board")
    packages={(l.get("name"),pkg.get("name")):pkg
              for l in b.findall("./libraries/library") for pkg in l.findall("./packages/package")}
    pads=set(); refs=set()
    for e in b.findall("./elements/element"):
        pkg=packages[(e.get("library"),e.get("package"))]
        for tag in ("pad","smd"):
            for pad in pkg.findall(tag):
                if not pad.get("name"): continue
                refs.add(e.get("name")); pads.add((e.get("name"),pad.get("name")))
    groups=group_counter([[(c.get("element"),c.get("pad")) for c in n.findall("contactref")]
                         for n in b.findall("./signals/signal")])
    stats={"version":root.get("version"),"elements":len(b.findall("./elements/element")),
           "signal_wires":len(b.findall("./signals/signal/wire")),
           "signal_vias":len(b.findall("./signals/signal/via")),
           "signal_polygons":len(b.findall("./signals/signal/polygon")),
           "plain_holes":len(b.findall("./plain/hole")),
           "dimension_wires":len(b.findall("./plain/wire[@layer='20']"))}
    return refs,pads,groups,stats
def sch_expected(path):
    t=ET.parse(path)
    refs={c.get("ref") for c in t.findall("./components/comp")}
    groups=group_counter([[(n.get("ref"),n.get("pin")) for n in net.findall("node")]
                          for net in t.findall("./nets/net")])
    return refs,groups
def eagle_schematic(path,expected_refs):
    root,s=eagle_root(path,"schematic")
    libs={l.get("name"):l for l in s.findall("./libraries/library")}
    parts={p.get("name"):p for p in s.findall("./parts/part")}
    pins={}; unresolved=[]
    for ref,part in parts.items():
        if ref not in expected_refs: continue
        lib=libs.get(part.get("library"))
        ds=next((x for x in lib.findall("./devicesets/deviceset") if x.get("name")==part.get("deviceset")),None) if lib is not None else None
        dev=next((x for x in ds.findall("./devices/device") if x.get("name")==part.get("device")),None) if ds is not None else None
        if dev is None: unresolved.append(ref); continue
        for c in dev.findall("./connects/connect"):
            pins[(ref,c.get("gate"),c.get("pin"))]=c.get("pad","").split()
    grouped=defaultdict(set); unmapped=[]
    for net in s.findall("./sheets/sheet/nets/net"):
        for n in net.findall("./segment/pinref"):
            ref=n.get("part")
            if ref not in expected_refs: continue
            key=(ref,n.get("gate"),n.get("pin"))
            if not pins.get(key): unmapped.append(key); continue
            for pad in pins[key]: grouped[net.get("name")].add((ref,pad))
    return set(parts)&expected_refs,group_counter(grouped.values()),{
        "version":root.get("version"),"sheets":len(s.findall("./sheets/sheet")),
        "unresolved_devices":unresolved,"unmapped_pins":unmapped,
        "extra_parts":sorted(set(parts)-expected_refs)}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--kicad-board",type=Path,required=True)
    ap.add_argument("--eagle-board",type=Path,required=True)
    ap.add_argument("--kicad-netlist",type=Path)
    ap.add_argument("--eagle-schematic",type=Path)
    ap.add_argument("--out",type=Path,default=Path("audit_eagle.json"))
    a=ap.parse_args()
    if bool(a.kicad_netlist)!=bool(a.eagle_schematic):
        ap.error("Provide both schematic arguments or neither")
    kr,kp,kg,ks=kicad_board(a.kicad_board)
    er,ep,eg,es=eagle_board(a.eagle_board)
    result={"status":"NON_QUALIFIE","board_net_groups":compare(kg,eg),
            "missing_board_refs":sorted(kr-er),"extra_board_refs":sorted(er-kr),
            "missing_pads":sorted(kp-ep),"extra_pads":sorted(ep-kp),
            "source_geometry_counts":ks,"eagle_geometry_counts":es,
            "geometry_validated":False,"eagle_7_7_open_tested":False}
    ok=kg==eg and kr==er and kp==ep
    if a.kicad_netlist:
        sr,sg=sch_expected(a.kicad_netlist)
        ar,ag,stats=eagle_schematic(a.eagle_schematic,sr)
        result["schematic_net_groups"]=compare(sg,ag)
        result["missing_schematic_refs"]=sorted(sr-ar)
        result["schematic_stats"]=stats
        result["source_schematic_vs_board_nets"]=compare(sg,kg)
        ok=ok and sr==ar and sg==ag and not stats["unresolved_devices"] and not stats["unmapped_pins"]
    result["connectivity_checks_pass"]=ok
    a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    print("Connectivity checks:", "PASS" if ok else "REVIEW REQUIRED", "; geometry not validated")
    return 0 if ok else 2
if __name__=="__main__": sys.exit(main())
