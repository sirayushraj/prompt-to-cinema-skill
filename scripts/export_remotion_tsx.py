#!/usr/bin/env python3
"""
export_remotion_tsx.py - Export any film.json to a Real React/TypeScript Remotion + Remocn Project (v15.0).

Lets developers and coding agents open any Prompt-to-Cinema project directly in Remotion Studio
and add any of Remocn's 935 MIT-licensed components via:
  npx shadcn@latest add @remocn/soft-blur-in @remocn/aurora-mesh ...
"""

import argparse
import json
from pathlib import Path


def export_remotion_project(film: dict, outdir: str) -> Path:
    root = Path(outdir)
    src = root / "src"
    src.mkdir(parents=True, exist_ok=True)
    meta = film.get("meta", {})
    shots = film.get("shots", [])
    fps = int(meta.get("fps", 30))
    width = int(meta.get("width", 1280))
    height = int(meta.get("height", 720))
    total_frames = max(fps, sum(int(round(float(s.get("duration_sec", 4.0)) * fps)) for s in shots))

    pkg = {
        "name": "prompt-to-cinema-remotion-export",
        "version": "1.0.0",
        "private": True,
        "scripts": {
            "dev": "remotion studio",
            "build": "remotion render MainComp out/video.mp4",
            "remocn:add": "npx shadcn@latest add @remocn/soft-blur-in",
        },
        "dependencies": {
            "react": "^19.0.0",
            "react-dom": "^19.0.0",
            "remotion": "^4.0.0",
            "@remotion/transitions": "^4.0.0",
        },
        "devDependencies": {
            "@remotion/cli": "^4.0.0",
            "typescript": "^5.6.0",
        },
    }
    (root / "package.json").write_text(json.dumps(pkg, indent=2) + "\n", encoding="utf-8")
    (src / "filmData.json").write_text(json.dumps(film, indent=2) + "\n", encoding="utf-8")

    root_tsx = f'''import React from "react";
import {{ Composition }} from "remotion";
import {{ MainComposition }} from "./Composition";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="MainComp"
    component={{MainComposition}}
    durationInFrames={{{total_frames}}}
    fps={{{fps}}}
    width={{{width}}}
    height={{{height}}}
  />
);
'''
    (src / "Root.tsx").write_text(root_tsx, encoding="utf-8")

    comp_tsx = '''import React from "react";
import { AbsoluteFill, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import film from "./filmData.json";

const SoftBlurIn: React.FC<{ text: string; accent: string }> = ({ text, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <div style={{ fontSize: 56, fontWeight: 800, textAlign: "center", maxWidth: 960, lineHeight: 1.12 }}>
      {text.split(" ").map((word, idx) => {
        const p = spring({ frame: Math.max(0, frame - idx * 2), fps, config: { damping: 16, stiffness: 180 } });
        const blur = Math.max(0, (1 - p) * 10);
        const y = (1 - p) * 18;
        return (
          <span
            key={idx}
            style={{
              display: "inline-block",
              margin: "0 0.14em",
              opacity: Math.min(1, p),
              filter: `blur(${blur.toFixed(1)}px)`,
              transform: `translateY(${y.toFixed(1)}px)`,
              color: /[\\d$%+]/.test(word) ? accent : "#F8FAFC",
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

export const MainComposition: React.FC = () => {
  const { fps } = useVideoConfig();
  const accent = "#F5B700";
  let offset = 0;
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 25% 30%, #1e1b4b, #0a0e17 70%)", color: "#F8FAFC", fontFamily: "Inter, sans-serif" }}>
      {film.shots.map((shot: any, idx: number) => {
        const durFrames = Math.max(1, Math.round((shot.duration_sec || 4) * fps));
        const from = offset;
        offset += durFrames;
        const line = (shot.dialogue || []).map((d: any) => d.text).join(" ") || shot.beat || `Beat ${idx + 1}`;
        return (
          <Sequence key={shot.id || idx} from={from} durationInFrames={durFrames}>
            <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", padding: 72 }}>
              <SoftBlurIn text={line} accent={accent} />
            </AbsoluteFill>
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
'''
    (src / "Composition.tsx").write_text(comp_tsx, encoding="utf-8")
    (src / "index.ts").write_text('import { registerRoot } from "remotion";\nimport { RemotionRoot } from "./Root";\nregisterRoot(RemotionRoot);\n', encoding="utf-8")
    return root


def main() -> int:
    parser = argparse.ArgumentParser(description="Export film.json into an editable React/TypeScript Remotion + Remocn project.")
    parser.add_argument("--film", required=True)
    parser.add_argument("--outdir", default="remotion_project")
    args = parser.parse_args()
    film = json.loads(Path(args.film).read_text(encoding="utf-8"))
    root = export_remotion_project(film, args.outdir)
    print(f"Exported React/TypeScript Remotion + Remocn project -> {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
