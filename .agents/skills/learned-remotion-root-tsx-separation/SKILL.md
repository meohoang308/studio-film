---
name: learned-remotion-root-tsx-separation
description: >-
  Prevents TypeScript TS1110 JSX parse errors in Remotion entrypoints by keeping registerRoot() in pure .ts and JSX <Composition> trees in .tsx.
---

# Kaizen Prevention Skill: `learned-remotion-root-tsx-separation`

## Observed Symptom
tsc --noEmit fails with TS1110 Type expected on remotion/index.ts when <Composition> JSX is placed inside a .ts file.

## Verified Root Cause
TypeScript treats angle brackets in .ts files as type assertions rather than JSX elements even when jsx: react-jsx is set in tsconfig.json.

## Mandatory Prevention & Fix Rules
- 1. Keep remotion/index.ts strictly pure TypeScript calling registerRoot(RemotionRoot).
- 2. Place all JSX <Composition> declarations inside remotion/Root.tsx.

## Verification Command
```powershell
npx.cmd tsc --noEmit
```
