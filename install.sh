#!/usr/bin/env bash
# Zero-Node universal installer for prompt-to-cinema-skill (v12.0).
# Links the skill into Claude Code, Codex, Cursor, Gemini CLI, Antigravity, OpenCode, or a custom dir.
set -euo pipefail

REPO_URL="${PTC_REPO_URL:-https://github.com/sirayushraj/prompt-to-cinema-skill.git}"
INSTALL_HOME="${HOME}/.prompt-to-cinema-skill"
SKILL_NAME="prompt-to-cinema-skill"

if [ ! -d "$INSTALL_HOME/.git" ]; then
  git clone --depth 1 "$REPO_URL" "$INSTALL_HOME"
else
  git -C "$INSTALL_HOME" pull --ff-only
fi

TARGETS=(
  "${HOME}/.claude/skills"
  "${HOME}/.codex/skills"
  "${HOME}/.cursor/skills"
  "${HOME}/.gemini/skills"
  "${HOME}/.antigravity/skills"
  "${HOME}/.config/opencode/skills"
)

linked=0
for dir in "${TARGETS[@]}"; do
  parent="$(dirname "$dir")"
  if [ -d "$parent" ]; then
    mkdir -p "$dir"
    ln -sfn "$INSTALL_HOME" "$dir/$SKILL_NAME"
    echo "Linked -> $dir/$SKILL_NAME"
    linked=$((linked + 1))
  fi
done

if [ "$linked" -eq 0 ]; then
  mkdir -p "${HOME}/.agents/skills"
  ln -sfn "$INSTALL_HOME" "${HOME}/.agents/skills/$SKILL_NAME"
  echo "Linked -> ${HOME}/.agents/skills/$SKILL_NAME"
fi

echo "Done. Verify your environment anytime with: python3 $INSTALL_HOME/scripts/check_setup.py"
