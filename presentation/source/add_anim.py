"""Add click-by-click fade-in animations to deck_raw.pptx using anim.json (one list of click steps per slide,
each step a list of shape names). Writes the final deck."""
import json
import re
import shutil
import sys
import zipfile

from lxml import etree

SRC, ANIM, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

plan = json.load(open(ANIM))


def shape_index(xml: bytes):
    """name -> (id, kind) for every shape on the slide."""
    root = etree.fromstring(xml)
    out = {}
    for kind, path in (("sp", ".//p:sp/p:nvSpPr/p:cNvPr"), ("pic", ".//p:pic/p:nvPicPr/p:cNvPr"),
                       ("gf", ".//p:graphicFrame/p:nvGraphicFramePr/p:cNvPr")):
        for el in root.iterfind(path, NS):
            out[el.get("name")] = (el.get("id"), kind)
    return out


def timing_xml(steps, idx):
    n = [2]

    def nid():
        n[0] += 1
        return n[0]

    clicks, bld = [], []
    for step in steps:
        effects = []
        for k, name in enumerate(step):
            spid, kind = idx[name]
            e, f, g = nid(), nid(), nid()
            node = "clickEffect" if k == 0 else "withEffect"
            grp = ' grpId="0"' if kind in ("sp", "gf") else ""
            effects.append(
                f'<p:par><p:cTn id="{e}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold"{grp} nodeType="{node}">'
                f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{f}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                f'<p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{g}" dur="400"/>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                f'</p:childTnLst></p:cTn></p:par>')
            if kind == "sp":
                bld.append(f'<p:bldP spid="{spid}" grpId="0" animBg="1"/>')
            elif kind == "gf":
                bld.append(f'<p:bldGraphic spid="{spid}" grpId="0"><p:bldAsOne/></p:bldGraphic>')
        a, b = nid(), nid()
        clicks.append(
            f'<p:par><p:cTn id="{a}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="{b}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            + "".join(effects) + '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
    return ('<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            + "".join(clicks) +
            '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst>'
            + ("<p:bldLst>" + "".join(bld) + "</p:bldLst>" if bld else "") + '</p:timing>')


zin = zipfile.ZipFile(SRC)
tmp = OUT + ".tmp"
with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        m = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", item.filename)
        if m:
            i = int(m.group(1)) - 1
            steps = [st for st in (plan[i] if i < len(plan) else []) if st]
            if steps:
                idx = shape_index(data)
                missing = [x for st in steps for x in st if x not in idx]
                assert not missing, (item.filename, missing[:5])
                xml = data.decode("utf-8")
                assert "<p:timing>" not in xml
                t = timing_xml(steps, idx)
                if "</p:clrMapOvr>" in xml:
                    xml = xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + t, 1)
                else:
                    xml = xml.replace("</p:sld>", t + "</p:sld>", 1)
                data = xml.encode("utf-8")
                print(f"slide {i + 1}: {len(steps)} clicks, {sum(len(s) for s in steps)} shapes")
        zout.writestr(item, data)
shutil.move(tmp, OUT)
