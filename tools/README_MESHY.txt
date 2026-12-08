MAKING THE REALISTIC HERO WITH MESHY  (what is needed, what it costs)

What I (Claude) could NOT do in the chat: call Meshy myself. The chat has no Meshy connector, the sandbox has no internet,
and Meshy needs YOUR private API key and YOUR credits. Everything else is prepared:

  tools/meshy_make_hero.py   one command that makes the character, textures it, rigs it and saves the GLBs
  tools/check_glb.py         tells you triangles, textures, skeleton and animations before you use the file
  models/HERO_PROMPT.txt     the exact character description used

COST (per attempt, in Meshy credits as listed on Meshy's API pricing page): 20 mesh + 10 textures + 5 rigging = 35.
Each retry costs 35 again. The script refuses to spend anything unless you add --approve, and stops if the plan
is above --max-credits (default 40). Check the credit price in your own Meshy dashboard before approving.

STEPS
 1. Meshy dashboard > API > create a key (starts with msy_). Buy/confirm API credits.
 2. In a terminal:   export MESHY_API_KEY=msy_xxxxxxxx
 3. Free dry run:    python3 tools/meshy_make_hero.py
 4. Real run:        python3 tools/meshy_make_hero.py --approve
 5. Check it:        python3 tools/check_glb.py models/hero.glb
 6. Re-deploy the folder (Netlify drop etc.). Open the game over https: your hero is now the Meshy model.

The game looks for models/hero.glb and, if present, models/hero_walk.glb, models/hero_run.glb and models/hero_idle.glb.
Missing files are fine: it falls back (no run clip -> walk, no idle clip -> a frozen first frame of walk, no model -> the
built-in character).

Meshy also has an official MCP server (it runs on your own computer with Claude Code / Claude Desktop, using your key).
Meshy lists a hosted version as "on the roadmap", so it cannot be added to this chat yet.
