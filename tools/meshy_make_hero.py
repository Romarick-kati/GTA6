#!/usr/bin/env python3
"""
Generate the GTA-6 hero character with the Meshy API and save it into ../models/

  Text-to-3D preview (mesh)  ->  refine (PBR textures)  ->  rigging (+ walk / run animations)
  Output files:  models/hero.glb  models/hero_walk.glb  models/hero_run.glb

NOTHING IS SPENT unless you pass --approve.  Without it the script only prints the plan and the credit cost.

Usage (Python 3.8+, no extra packages):
  1) Put your key in the environment:   export MESHY_API_KEY=msy_...      (Windows: set MESHY_API_KEY=msy_...)
  2) Dry run (free):                    python3 tools/meshy_make_hero.py
  3) Spend credits after you agree:     python3 tools/meshy_make_hero.py --approve
  4) Check the result:                  python3 tools/check_glb.py models/hero.glb

If it stops half-way (network, timeout) just run the same command again: finished steps are remembered in
tools/meshy_tasks.json and are NOT paid for twice. Use --fresh to start over (that costs credits again).
"""
import argparse, json, os, sys, time, urllib.request, urllib.error

API = os.environ.get("MESHY_API_BASE", "https://api.meshy.ai")   # only changed for offline testing
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE = os.path.join(HERE, "meshy_tasks.json")
# Credits per step as listed on Meshy's API pricing page when this script was written. Confirm in your dashboard.
COST = {"preview": 20, "refine": 10, "rigging": 5}

PROMPT = ("A realistic adult male civilian pedestrian for a modern open-world city game, early thirties, athletic average "
          "build, natural realistic face with short black hair and light stubble, detailed skin, wearing a dark grey zip-up "
          "jacket over a plain white t-shirt, dark blue slim jeans and white-soled sneakers, small wristwatch, neutral "
          "relaxed standing pose with arms slightly away from the body, full body, clean realistic PBR materials, no weapons, "
          "no hat, no props.")


def call(method, path, key, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        hints = {401: "API key rejected - check MESHY_API_KEY", 402: "not enough credits",
                 429: "rate limited - wait a minute and re-run"}
        sys.exit("Meshy returned HTTP %d for %s %s\n%s\n%s" % (e.code, method, path, hints.get(e.code, ""), msg))


def poll(path, key, label, timeout=1500):
    t0, last = time.time(), None
    while time.time() - t0 < timeout:
        t = call("GET", path, key)
        st, pr = t.get("status"), t.get("progress", 0)
        if (st, pr) != last:
            print("  %-9s %-11s %3s%%" % (label, st, pr)); last = (st, pr)
        if st == "SUCCEEDED":
            return t
        if st in ("FAILED", "CANCELED"):
            sys.exit("%s task %s: %s" % (label, st, (t.get("task_error") or {}).get("message", "")))
        time.sleep(6)
    sys.exit("%s timed out - run the script again to resume" % label)


def download(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    print("  saved %s (%.1f MB)" % (os.path.relpath(dest, ROOT), os.path.getsize(dest) / 1e6))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--approve", action="store_true", help="actually spend credits")
    ap.add_argument("--max-credits", type=int, default=40, help="refuse to run if the plan costs more (default 40)")
    ap.add_argument("--polycount", type=int, default=15000, help="target triangles (default 15000, phone friendly)")
    ap.add_argument("--height", type=float, default=1.78, help="character height in metres for rigging")
    ap.add_argument("--prompt", default=PROMPT)
    ap.add_argument("--out", default=os.path.join(ROOT, "models"))
    ap.add_argument("--fresh", action="store_true", help="ignore remembered tasks and start over")
    a = ap.parse_args()

    state = {} if a.fresh or not os.path.exists(STATE) else json.load(open(STATE))
    todo = [k for k in ("preview", "refine", "rigging") if k not in state]
    cost = sum(COST[k] for k in todo)
    print("Plan:", " -> ".join(todo) if todo else "everything already done, only downloading")
    print("Estimated cost: %d Meshy credits (preview %d + refine %d + rigging %d, only the steps still to do)."
          % (cost, COST["preview"], COST["refine"], COST["rigging"]))
    if cost > a.max_credits:
        sys.exit("Plan costs %d credits, above --max-credits %d. Raise the limit if you accept it." % (cost, a.max_credits))
    if not a.approve:
        print("\nDRY RUN - nothing was sent and nothing was spent. Re-run with --approve to start.")
        return
    key = os.environ.get("MESHY_API_KEY")
    if not key:
        sys.exit("Set MESHY_API_KEY first (Meshy dashboard > API).")

    def save():
        json.dump(state, open(STATE, "w"), indent=2)

    if "preview" not in state:
        print("1/3 preview mesh ...")
        state["preview"] = call("POST", "/openapi/v2/text-to-3d", key, {
            "mode": "preview", "prompt": a.prompt, "ai_model": "meshy-6", "topology": "triangle",
            "should_remesh": True, "target_polycount": a.polycount, "pose_mode": "t-pose", "target_formats": ["glb"]})["result"]
        save()
    poll("/openapi/v2/text-to-3d/" + state["preview"], key, "preview")
    if "refine" not in state:
        print("2/3 textures (PBR) ...")
        state["refine"] = call("POST", "/openapi/v2/text-to-3d", key, {
            "mode": "refine", "preview_task_id": state["preview"], "enable_pbr": True, "ai_model": "meshy-6"})["result"]
        save()
    poll("/openapi/v2/text-to-3d/" + state["refine"], key, "refine")
    if "rigging" not in state:
        print("3/3 rigging ...")
        state["rigging"] = call("POST", "/openapi/v1/rigging", key,
                                {"input_task_id": state["refine"], "height_meters": a.height})["result"]
        save()
    t = poll("/openapi/v1/rigging/" + state["rigging"], key, "rigging")
    res = t.get("result", {})
    anim = res.get("basic_animations", {})
    print("Downloading ...")
    download(res["rigged_character_glb_url"], os.path.join(a.out, "hero.glb"))
    if anim.get("walking_glb_url"):
        download(anim["walking_glb_url"], os.path.join(a.out, "hero_walk.glb"))
    if anim.get("running_glb_url"):
        download(anim["running_glb_url"], os.path.join(a.out, "hero_run.glb"))
    print("\nDone. Now run:  python3 tools/check_glb.py models/hero.glb")
    print("Then reload the game over http(s) - the hero is replaced automatically.")


if __name__ == "__main__":
    main()
