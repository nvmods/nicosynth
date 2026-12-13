#!/usr/bin/env python3
"""Separate two-design, five-copy power panel. No release to fabrication."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import subprocess

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"panel_R03"))
import generer_panel as g
from power_design import cli_path,run

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--build",type=Path,default=HERE/"build_power")
    ap.add_argument("--out",type=Path,default=HERE/"build_p03")
    a=ap.parse_args();src=a.build.resolve();out=a.out.resolve()
    data=json.loads((src/"rapport_power.json").read_text(encoding="utf-8"))
    if data.get("revision")!="HYBRID_V2": raise RuntimeError("Regenerate the hybrid power project; obsolete Traco build rejected")
    by_name={r["name"]:r for r in data["boards"]}
    names=("NS_PSU90","NS_BUS12")
    # Do not silently panelize missing or non-parity schematics.
    for name in names:
        r=by_name[name]
        if not r.get("pcb_generated") or not r.get("pcb_pad_parity") or not r.get("schematic_parity"):
            raise RuntimeError("Missing or non-parity design: "+name)
    if by_name["NS_PSU90"].get("routing_status")!="ROUTED_REVIEWED":
        raise RuntimeError("Hybrid PSU routing not reviewed; P03 blocked. Complete source routing and qualification first.")
    if any(by_name[n].get("drc_exit")!=0 or by_name[n].get("erc_exit")!=0 for n in names):
        raise RuntimeError("Source DRC/ERC must pass before P03 generation")
    out.mkdir(parents=True,exist_ok=False)
    g.native_init();p=g.p
    items=[]
    for name in names:
        path=src/name/(name+".kicad_pcb")
        board=p.LoadBoard(str(path))
        if board is None or board.GetCopperLayerCount()!=2 or board.GetDesignSettings().GetBoardThickness()!=g.mm(1.6):
            raise RuntimeError("Bad power board stackup: "+name)
        bb=g.findBoardBoundingBox(board)
        items.append({"id":name,"path":path,"w":bb.GetWidth(),"h":bb.GetHeight(),"count":g.count(board)})
    rail,gap,moat=g.mm(7),g.mm(7),g.mm(2.5)
    w,h=g.pack(items,g.mm(300),rail,gap)
    panelpath=out/"NicoSynth_R03_P03_POWER_2L_2OZ_NON_QUALIFIE.kicad_pcb"
    panel=g.Panel(str(panelpath));shapes=[]
    for item in items:
        before=g.count(panel.board)
        panel.appendBoard(str(item["path"]),p.VECTOR2I(item["x"]+g.mm(20),item["y"]+g.mm(20)),
            origin=g.Origin.TopLeft,tolerance=g.mm(5),inheritDrc=False,
            interpretAnnotations=False,refRenamer=lambda n,r:f"{r}_{n+1}",bakeRef=True)
        after=g.count(panel.board)
        if tuple(a-b for a,b in zip(after,before))!=item["count"]:
            raise RuntimeError("Panel inventory mismatch: "+item["id"])
        geom=panel.substrates[-1].substrates
        if geom.geom_type!="Polygon" or not geom.is_valid:raise RuntimeError("Invalid contour")
        shapes.append(geom)
    outer=g.box(g.mm(20),g.mm(20),g.mm(20)+w,g.mm(20)+h)
    for i,shape in enumerate(shapes):
        if not outer.contains(shape.buffer(moat)):raise RuntimeError("Board touches frame")
        if any(shape.distance(s)<2*moat+g.mm(.5) for s in shapes[:i]):raise RuntimeError("Board separation")
    tabs=g.append_tabs(panel,shapes,outer,moat)
    panel.addCornerTooling(4,g.mm(3.5),g.mm(3.5),g.mm(3))
    if panel.sourcePaths:raise RuntimeError("Unexpected source project inheritance")
    try:panel.save(refillAllZones=True)
    except Exception:
        if panelpath.exists():panelpath.rename(panelpath.with_name("INCOMPLET_"+panelpath.name))
        raise
    report={"status":"NON_QUALIFIE","configuration":"P03_POWER","order_quantity":5,
       "pcb_per_panel":2,"pcb_per_order":10,"required_copper_oz_each_layer":2,
       "width_mm":w/1e6,"height_mm":h/1e6,"tabs":tabs,
       "stock":{"NS_PSU90":5,"NS_BUS12":5,"bus_ports_total":60},
       "source_report":str(src/"rapport_power.json"),"source_drc":[by_name[n].get("drc_exit") for n in names],
       "source_erc":[by_name[n].get("erc_exit") for n in names],
       "fabrication_release":False}
    cli=cli_path()
    if cli:report["drc_exit"]=run(cli,["pcb","drc","--exit-code-violations","-o",out/"DRC_PANEL.txt",panelpath],out/"DRC_console.txt")
    else:report["drc_exit"]=None
    # Keep copies of both independently editable schematics and source boards;
    # neither schematic is a panel forward-annotation source.
    for name in names:shutil.copytree(src/name,out/"sources"/name)
    (out/"rapport.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    print("P03 candidate only; require 2 oz on both layers, DRC and bench validation.")
    return 0 if report["drc_exit"]==0 and all(x==0 for x in report["source_drc"]+report["source_erc"]) else 2
if __name__=="__main__":sys.exit(main())
