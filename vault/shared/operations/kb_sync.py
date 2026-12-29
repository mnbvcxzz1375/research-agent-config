#!/usr/bin/env python3
"""Explicit, offline shared-note synchronization. No deletes or implicit overwrites."""
import argparse, hashlib, json, os, tempfile, zipfile
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone

def sha(data): return hashlib.sha256(data).hexdigest()
def filehash(p): return sha(p.read_bytes()) if p.is_file() else None
def dump(data): return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def validate(rel):
    p=PurePosixPath(rel)
    if p.is_absolute() or p.parts[:1]!=("shared",) or p.suffix.lower()!=".md" or any(i in ("", ".", "..") or i.startswith(".") or ":" in i or "\\" in i for i in p.parts) or p.as_posix()!=rel:
        raise ValueError("invalid shared Markdown path: "+rel)
    return p
def target(root,rel):
    root=Path(root).resolve(strict=True)
    p=validate(rel)
    dest=root.joinpath(*p.parts)
    cur=root
    for name in p.parts:
        cur=cur/name
        if cur.is_symlink(): raise ValueError("symlink refused: "+rel)
    if not dest.resolve().is_relative_to(root): raise ValueError("outside vault")
    return dest
def manifest(root):
    paths={}
    for p in sorted((root/"shared").rglob("*.md")):
        rel=p.relative_to(root).as_posix()
        try: d=target(root,rel)
        except ValueError: continue
        if d.is_file(): paths[rel]=filehash(d)
    return {"format":1,"files":paths}
def compare(a,b):
    a=a["files"]; b=b["files"]
    return {k:sorted(p for p in a.keys()|b.keys() if (("same" if a[p]==b[p] else "different") if p in a and p in b else ("left_only" if p in a else "right_only"))==k) for k in ("same","different","left_only","right_only")}
def pack(root,base,out,paths):
    if not paths or len(set(paths))!=len(paths): raise ValueError("explicit unique paths required")
    entries={}
    blobs={}
    for rel in paths:
        p=target(root,rel)
        if not p.is_file(): raise FileNotFoundError(rel)
        data=p.read_bytes()
        data.decode("utf-8-sig")  # only text Markdown
        h=sha(data)
        old=base["files"].get(rel)
        if old==h: continue
        entries[rel]={"before":old,"after":h}
        blobs[rel]=data
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json",dump({"format":1,"files":entries}))
        for rel,data in blobs.items(): z.writestr(rel,data)
    return {"changed":len(entries),"paths":list(entries)}
def apply_bundle(root,bundle,write=False):
    with zipfile.ZipFile(bundle) as z:
        entries=json.loads(z.read("manifest.json"))["files"]
        if len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!={"manifest.json",*entries}: raise ValueError("unexpected bundle entries")
        blobs={}; changes=[]; conflict=[]; same=[]
        for rel,rec in entries.items():
            dest=target(root,rel); data=z.read(rel)
            data.decode("utf-8-sig")
            if sha(data)!=rec["after"]: raise ValueError("SHA mismatch: "+rel)
            if dest.exists() and not dest.is_file(): raise ValueError("not a regular file: "+rel)
            cur=filehash(dest)
            if cur==rec["after"]: same.append(rel)
            elif cur==rec["before"]: changes.append(rel); blobs[rel]=data
            else: conflict.append(rel)
    report={"same":same,"changes":changes,"conflict":conflict,"written":False}
    if not write or conflict or not changes: return report
    # Re-check before any write; preserve original bytes under a local backup.
    for rel in changes:
        if filehash(target(root,rel))!=entries[rel]["before"]: raise RuntimeError("changed since preview: "+rel)
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup=root/".kb-sync-backups"/stamp
    if (root/".kb-sync-backups").is_symlink(): raise ValueError("backup symlink")
    backup.mkdir(parents=True,exist_ok=False)
    for rel in changes:
        dest=target(root,rel)
        if dest.is_file():
            b=backup.joinpath(*PurePosixPath(rel).parts)
            b.parent.mkdir(parents=True,exist_ok=True)
            b.write_bytes(dest.read_bytes())
    (backup/"manifest.json").write_text(dump(entries),encoding="utf-8")
    for rel in changes:
        dest=target(root,rel)
        if filehash(dest)!=entries[rel]["before"]: raise RuntimeError("changed during apply; earlier writes retained with backups: "+rel)
        dest.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix=".kb-",dir=dest.parent)
        with os.fdopen(fd,"wb") as f: f.write(blobs[rel])
        os.replace(name,dest)
        if filehash(dest)!=entries[rel]["after"]: raise RuntimeError("post-write SHA mismatch: "+rel)
    report["written"]=True
    return report
def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        a=Path(tmp)/"a"; b=Path(tmp)/"b"
        for d in (a,b): (d/"shared").mkdir(parents=True); (d/"shared/x.md").write_text("base",encoding="utf-8")
        base=manifest(a); (a/"shared/x.md").write_text("new",encoding="utf-8")
        (a/"shared/y.md").write_text("add",encoding="utf-8")
        z=Path(tmp)/"delta.zip"
        assert pack(a,base,z,["shared/x.md","shared/y.md"])["changed"]==2
        assert len(apply_bundle(b,z)["changes"])==2 and (b/"shared/x.md").read_text()=="base"
        (b/"shared/x.md").write_text("conflict",encoding="utf-8")
        assert apply_bundle(b,z,True)["conflict"]==["shared/x.md"] and not (b/"shared/y.md").exists()
        (b/"shared/x.md").write_text("base",encoding="utf-8")
        assert apply_bundle(b,z,True)["written"] and manifest(a)==manifest(b)
        assert not apply_bundle(b,z,True)["written"]
        assert any(p.read_text()=="base" for p in (b/".kb-sync-backups").rglob("x.md"))
        try: validate("shared/../evil.md"); raise AssertionError("unsafe path")
        except ValueError: pass
    print("PASS: diff/add/update/conflict/dry-run/repeat/path guard/backup")
def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("snapshot"); a.add_argument("--root",required=True); a.add_argument("--out",required=True)
    a=s.add_parser("compare"); a.add_argument("--left",required=True); a.add_argument("--right",required=True)
    a=s.add_parser("pack"); a.add_argument("--root",required=True); a.add_argument("--base",required=True); a.add_argument("--out",required=True); a.add_argument("--paths",nargs="+",required=True)
    a=s.add_parser("apply"); a.add_argument("--root",required=True); a.add_argument("--bundle",required=True); a.add_argument("--write",action="store_true")
    s.add_parser("selftest"); x=p.parse_args()
    if x.cmd=="selftest": selftest(); return
    if x.cmd=="compare": print(dump(compare(load(x.left),load(x.right)))); return
    root=Path(x.root).resolve(strict=True)
    if not (root/"shared").is_dir() or (root/"shared").is_symlink(): raise ValueError("not a local vault")
    if x.cmd=="snapshot":
        m=manifest(root); Path(x.out).write_text(dump(m),encoding="utf-8"); print(dump({"files":len(m["files"])}))
    elif x.cmd=="pack": print(dump(pack(root,load(x.base),Path(x.out),x.paths)))
    else: print(dump(apply_bundle(root,Path(x.bundle),x.write)))
if __name__=="__main__": main()
