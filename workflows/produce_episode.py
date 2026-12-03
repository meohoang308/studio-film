"""
Antigravity Dynamic Workflow Orchestrator (`workflows/produce_episode.py`).
Run via Antigravity's `run_workflow` tool:
  run_workflow(ScriptPath="f:/VCB/ck/studio-film/workflows/produce_episode.py", Args={"episode": "ep01_chiec_dep_to_ong"})
Fans out specialized subagents and multi-threaded pipeline gates cleanly across all 7 stages!
"""

series = args.get("series", "dai-chien-chung-cu")
episode = args.get("episode", "ep01_chiec_dep_to_ong")
provider = args.get("provider", None)
provider_flag = f" --provider {provider}" if provider else ""

phase("1. Story Audit & Pre-Production Lock")
story_res = await agent(
    f"Audit story, syllable discipline, and 3-touch clue ledger for series='{series}', episode='{episode}' "
    f"by running `uv run python scripts/audit_story_gate.py --series {series} --episode {episode}`. "
    f"Return PASS summary.",
    schema={"type": "string"},
    role="Showrunner Story Gate",
)
log(story_res)

phase("2. Parallel Pre-Vis (Voice Animatic + Sound Kit)")
previs_tasks = [
    ("Voice Animatic", f"uv run python scripts/build_voice_animatic.py --series {series} --episode {episode}"),
    ("Season Sound Kit", f"uv run python scripts/generate_sound_kit.py --series {series}"),
]
await parallel(
    previs_tasks,
    lambda item: agent(
        f"Execute `{item[1]}` and report concise completion metrics.",
        schema={"type": "string"},
        role=item[0],
    ),
)

phase("3. 3D Euclidean Blockout & Clay Cinematography Prompts")
dir_res = await agent(
    f"Run `node scripts/render_3d_layout.mjs --series {series} --episode {episode}` followed by "
    f"`uv run python scripts/compile_and_audit_prompts.py --series {series} --episode {episode}`. "
    f"Confirm BLOCKOUT_3D_READY and DRAMATURGY_AUDIT_PASS.",
    schema={"type": "string"},
    role="3D & Clay Director",
)
log(dir_res)

phase("4. Keyframes, Gate 3 Vision QC, Video & LAB Color Match")
render_res = await agent(
    f"Execute in sequence for series='{series}' episode='{episode}':\n"
    f"1. `uv run python scripts/flow_driver.py --series {series} --episode {episode} --stage keyframes{provider_flag}`\n"
    f"2. `uv run python scripts/verify_continuity_gate.py --series {series} --episode {episode} --mode keyframe`\n"
    f"3. `uv run python scripts/flow_driver.py --series {series} --episode {episode} --stage veo{provider_flag}`\n"
    f"4. `uv run python scripts/verify_continuity_gate.py --series {series} --episode {episode} --mode video`\n"
    f"Report provider used and QC results.",
    schema={"type": "string"},
    role="Flow & Continuity QC",
)
log(render_res)

phase("5. Acoustic Scoring, Parallel Remotion NLE & YouTube Mastering")
post_res = await agent(
    f"Execute post-production for series='{series}' episode='{episode}':\n"
    f"1. `uv run python scripts/score_episode_audio.py --series {series} --episode {episode}`\n"
    f"2. `node scripts/render_episode_nle.mjs --series {series} --episode {episode}`\n"
    f"3. `uv run python scripts/master_and_package_yt.py --series {series} --episode {episode}`\n"
    f"Return final paths and -14 LUFS loudness verification.",
    schema={"type": "string"},
    role="Sound & Remotion NLE",
)
log(post_res)
print(post_res)
