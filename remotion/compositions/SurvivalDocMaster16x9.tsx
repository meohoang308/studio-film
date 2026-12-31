import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Loop,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type {
  SurvivalBeat,
  SurvivalDecisionFork,
  SurvivalEpisodePlan,
} from "../../schemas/survival_models";

export interface SurvivalDocMasterProps {
  plan: SurvivalEpisodePlan;
  audioMasterRel?: string;
  burnSubtitles?: boolean;
  startSec?: number;
  endSec?: number;
}

const PALETTE = {
  bg: "#0B111A",
  slate: "#111827",
  blue: "#1E3A5F",
  amber: "#F59E0B",
  crimson: "#DC2626",
  emerald: "#10B981",
  text: "#F3F4F6",
  muted: "#9CA3AF",
};

function dangerColor(level: string): string {
  switch (String(level || "").toUpperCase()) {
    case "EXTREME":
    case "CRITICAL":
      return PALETTE.crimson;
    case "WARNING":
      return PALETTE.amber;
    case "SAFE":
      return PALETTE.emerald;
    default:
      return "#38BDF8";
  }
}

/* ------------------------------------------------------------------ */
/*  Layer 3: Deterministic Storm Rain, Debris & Lightning Particles   */
/* ------------------------------------------------------------------ */
const StormParticles: React.FC<{ windMph: number }> = ({ windMph }) => {
  const frame = useCurrentFrame();
  if (windMph < 15) return null;
  const intensity = Math.min(1, windMph / 200);
  const count = Math.round(14 + intensity * 30);
  const slant = 12 + intensity * 32;
  const speed = 22 + intensity * 55;
  const flashOn =
    windMph >= 120 && (frame % 137 === 12 || frame % 137 === 13 || frame % 211 === 41);

  return (
    <AbsoluteFill style={{ pointerEvents: "none", overflow: "hidden" }}>
      <svg width={1920} height={1080} style={{ opacity: 0.22 + intensity * 0.35 }}>
        {Array.from({ length: count }).map((_, i) => {
          const seed = i * 97.31;
          const x = ((seed * 19.7 + frame * (speed * 0.45)) % 2200) - 140;
          const y = ((seed * 41.3 + frame * speed) % 1280) - 100;
          const len = 34 + (i % 5) * 14 + intensity * 30;
          return (
            <line
              key={i}
              x1={x}
              y1={y}
              x2={x - slant}
              y2={y + len}
              stroke={i % 9 === 0 ? "#CBD5E1" : "#64748B"}
              strokeWidth={i % 7 === 0 ? 2.2 : 1.2}
              strokeLinecap="round"
            />
          );
        })}
      </svg>
      {flashOn && (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 60% 20%, rgba(186,230,253,0.28), rgba(11,17,26,0) 65%)",
          }}
        />
      )}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/*  Layer 2: Pure-Code Tactical SVG Diagrams (`remotion_hud` beats)   */
/* ------------------------------------------------------------------ */
const DopplerRadarMap: React.FC<{ beat: SurvivalBeat; localFrame: number }> = ({
  beat,
  localFrame,
}) => {
  const sweepAngle = (localFrame * 3.8) % 360;
  const pulse = 0.75 + 0.25 * Math.sin(localFrame * 0.22);
  const stormDrift = Math.min(180, localFrame * 0.65);

  return (
    <AbsoluteFill
      style={{
        background:
          "radial-gradient(circle at 45% 50%, #102436 0%, #0B111A 78%)",
        justifyContent: "center",
        alignItems: "center",
      }}
    >
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        {/* Tactical grid */}
        {Array.from({ length: 16 }).map((_, i) => (
          <line
            key={`vx${i}`}
            x1={i * 128}
            y1={0}
            x2={i * 128}
            y2={1080}
            stroke="rgba(56,189,248,0.08)"
            strokeWidth={1}
          />
        ))}
        {Array.from({ length: 9 }).map((_, i) => (
          <line
            key={`hy${i}`}
            x1={0}
            y1={i * 128}
            x2={1920}
            y2={i * 128}
            stroke="rgba(56,189,248,0.08)"
            strokeWidth={1}
          />
        ))}

        {/* Range rings */}
        {[170, 310, 460].map((r, i) => (
          <circle
            key={r}
            cx={960}
            cy={540}
            r={r}
            fill="none"
            stroke={`rgba(56,189,248,${0.26 - i * 0.06})`}
            strokeWidth={2}
            strokeDasharray="10 10"
          />
        ))}

        {/* Rotating radar sweep wedge */}
        <g transform={`translate(960,540) rotate(${sweepAngle})`}>
          <path
            d="M 0 0 L 460 0 A 460 460 0 0 0 385 -255 Z"
            fill="url(#sweepGrad)"
          />
        </g>
        <defs>
          <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="rgba(16,185,129,0.0)" />
            <stop offset="100%" stopColor="rgba(16,185,129,0.34)" />
          </linearGradient>
        </defs>

        {/* I-44 Highway corridor */}
        <path
          d="M 140 760 Q 680 610 1120 490 T 1790 310"
          fill="none"
          stroke="#F59E0B"
          strokeWidth={5}
          strokeDasharray="18 10"
          opacity={0.7}
        />
        <text x={1480} y={355} fill="#F59E0B" fontSize={26} fontWeight={800} fontFamily="monospace">
          I-44 CORRIDOR
        </text>

        {/* Supercell Hook Echo signature */}
        <g transform={`translate(${640 + stormDrift}, ${580 - stormDrift * 0.35})`}>
          <ellipse cx={0} cy={-40} rx={210} ry={125} fill="rgba(16,185,129,0.34)" transform="rotate(-18)" />
          <ellipse cx={-25} cy={-20} rx={135} ry={78} fill="rgba(245,158,11,0.52)" transform="rotate(-18)" />
          <path
            d="M 40 -10 C 90 55, 45 125, -25 100 C -85 80, -70 20, -20 15"
            fill="rgba(220,38,38,0.82)"
            stroke="#FCA5A5"
            strokeWidth={3}
          />
          <circle cx={-10} cy={72} r={26 * pulse} fill="none" stroke="#FFFFFF" strokeWidth={3} />
          <circle cx={-10} cy={72} r={11} fill="#FFFFFF" />
          <text x={-165} y={145} fill="#FCA5A5" fontSize={28} fontWeight={900} fontFamily="monospace">
            HOOK ECHO • DEBRIS BALL
          </text>
        </g>

        {/* NWS Tornado Warning Polygon */}
        <polygon
          points="700,660 1120,410 1320,540 890,760"
          fill={`rgba(220,38,38,${0.12 + pulse * 0.08})`}
          stroke="#DC2626"
          strokeWidth={4}
        />

        {/* Survivor Pin */}
        <circle cx={1090} cy={515} r={14} fill="#F59E0B" />
        <circle cx={1090} cy={515} r={26 + (localFrame % 30)} fill="none" stroke="#F59E0B" strokeWidth={3} opacity={1 - (localFrame % 30) / 30} />
        <text x={1126} y={525} fill="#F3F4F6" fontSize={30} fontWeight={900} fontFamily="monospace">
          YOU • 800 YDS
        </text>
      </svg>
      <div
        style={{
          position: "absolute",
          bottom: 130,
          left: 110,
          right: 110,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderTop: "2px solid rgba(56,189,248,0.3)",
          paddingTop: 16,
          fontFamily: "monospace",
          color: PALETTE.text,
          fontSize: 22,
          letterSpacing: 1.5,
        }}
      >
        <span>DOPPLER REFLECTIVITY • {beat.act_title}</span>
        <span style={{ color: PALETTE.amber }}>
          WARNING LEAD: ~13 MIN AVG (NWS/SPC)
        </span>
      </div>
    </AbsoluteFill>
  );
};

const VenturiOverpassDiagram: React.FC<{ localFrame: number }> = ({
  localFrame,
}) => {
  const arrowOffset = (localFrame * 9) % 140;
  return (
    <AbsoluteFill style={{ background: "#0B111A" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <text x={110} y={185} fill="#F3F4F6" fontSize={44} fontWeight={900} fontFamily="sans-serif">
          VENTURI EFFECT — WHY OVERPASSES KILL
        </text>
        <text x={110} y={228} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          CONSTRICTED AIRFLOW ACCELERATES 190 MPH → 240+ MPH UNDER GIRDERS
        </text>

        {/* Ground plane & Embankment */}
        <path
          d="M 80 760 L 520 760 L 760 560 L 1160 560 L 1400 760 L 1840 760 L 1840 940 L 80 940 Z"
          fill="#162231"
          stroke="#334155"
          strokeWidth={4}
        />
        {/* Concrete Overpass Deck */}
        <rect x={680} y={405} width={560} height={74} rx={6} fill="#374151" stroke="#9CA3AF" strokeWidth={3} />
        <rect x={715} y={479} width={490} height={24} fill="#1F2937" stroke="#6B7280" strokeWidth={2} />
        <text x={820} y={452} fill="#F9FAFB" fontSize={26} fontWeight={900} fontFamily="monospace">
          CONCRETE DECK
        </text>

        {/* Accelerated Crimson Streamlines through Narrow Girder Gap */}
        {[512, 530, 548].map((y, idx) => (
          <g key={y}>
            <line
              x1={160}
              y1={y + (idx - 1) * 35}
              x2={680}
              y2={y}
              stroke="#F59E0B"
              strokeWidth={5}
              strokeDasharray="24 14"
              strokeDashoffset={-arrowOffset}
            />
            <line
              x1={680}
              y1={y}
              x2={1240}
              y2={y}
              stroke="#DC2626"
              strokeWidth={9}
              strokeDasharray="34 12"
              strokeDashoffset={-arrowOffset * 1.9}
            />
            <line
              x1={1240}
              y1={y}
              x2={1760}
              y2={y + (idx - 1) * 35}
              stroke="#EF4444"
              strokeWidth={5}
              strokeDasharray="24 14"
              strokeDashoffset={-arrowOffset * 1.4}
            />
          </g>
        ))}

        {/* FATAL badge under overpass */}
        <rect x={795} y={595} width={330} height={68} rx={10} fill="rgba(220,38,38,0.22)" stroke="#DC2626" strokeWidth={3} />
        <text x={825} y={640} fill="#FCA5A5" fontSize={32} fontWeight={900} fontFamily="monospace">
          ✕ 240+ MPH FATAL
        </text>

        {/* Safe low ditch zone on right */}
        <path
          d="M 1450 760 Q 1580 865 1710 760"
          fill="#0B111A"
          stroke="#10B981"
          strokeWidth={5}
        />
        <circle cx={1580} cy={804} r={14} fill="#10B981" />
        <rect x={1425} y={635} width={320} height={68} rx={10} fill="rgba(16,185,129,0.18)" stroke="#10B981" strokeWidth={3} />
        <text x={1452} y={680} fill="#6EE7B7" fontSize={28} fontWeight={900} fontFamily="monospace">
          ✓ LOW DITCH COVER
        </text>

        {/* Velocity readouts */}
        <text x={170} y={445} fill="#F59E0B" fontSize={34} fontWeight={900} fontFamily="monospace">
          INFLOW: 190 MPH
        </text>
        <text x={1350} y={445} fill="#DC2626" fontSize={34} fontWeight={900} fontFamily="monospace">
          CONSTRICTED: 245 MPH
        </text>
      </svg>
    </AbsoluteFill>
  );
};

const HouseShelterFloorplan: React.FC<{ localFrame: number }> = ({
  localFrame,
}) => {
  const pulse = 0.72 + 0.28 * Math.sin(localFrame * 0.2);
  return (
    <AbsoluteFill style={{ background: "#0B111A" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <text x={110} y={185} fill="#F3F4F6" fontSize={44} fontWeight={900} fontFamily="sans-serif">
          INTERIOR CORE SHELTER HIERARCHY
        </text>
        <text x={110} y={228} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          PUT MAXIMUM WALL LAYERS BETWEEN YOUR SKULL AND 200+ MPH DEBRIS
        </text>

        {/* Outer brick shell */}
        <rect x={360} y={280} width={1200} height={620} rx={8} fill="#111827" stroke="#DC2626" strokeWidth={12} />
        {/* Outer rooms */}
        <rect x={380} y={300} width={380} height={580} fill="rgba(220,38,38,0.12)" stroke="#475569" strokeWidth={3} />
        <text x={445} y={585} fill="#FCA5A5" fontSize={30} fontWeight={800} fontFamily="monospace">
          LIVING ROOM
        </text>
        <text x={445} y={625} fill="#EF4444" fontSize={22} fontFamily="monospace">
          ✕ GLASS SHRAPNEL
        </text>

        <rect x={1160} y={300} width={380} height={580} fill="rgba(220,38,38,0.12)" stroke="#475569" strokeWidth={3} />
        <text x={1235} y={585} fill="#FCA5A5" fontSize={30} fontWeight={800} fontFamily="monospace">
          BEDROOM
        </text>
        <text x={1235} y={625} fill="#EF4444" fontSize={22} fontFamily="monospace">
          ✕ OUTER WALL
        </text>

        {/* Middle hallway */}
        <rect x={760} y={300} width={400} height={580} fill="rgba(245,158,11,0.12)" stroke="#F59E0B" strokeWidth={4} />
        <text x={858} y={355} fill="#FCD34D" fontSize={26} fontWeight={800} fontFamily="monospace">
          HALLWAY (4 WALLS)
        </text>

        {/* Center Safe Core Bathroom */}
        <rect
          x={820}
          y={415}
          width={280}
          height={340}
          rx={10}
          fill={`rgba(16,185,129,${0.2 + pulse * 0.14})`}
          stroke="#10B981"
          strokeWidth={7}
        />
        <rect x={855} y={465} width={210} height={110} rx={26} fill="#0F172A" stroke="#6EE7B7" strokeWidth={4} />
        <text x={885} y={530} fill="#6EE7B7" fontSize={26} fontWeight={900} fontFamily="monospace">
          TUB CORE
        </text>
        <text x={850} y={635} fill="#A7F3D0" fontSize={28} fontWeight={900} fontFamily="monospace">
          ✓ BEST SHELTER
        </text>
        <text x={845} y={672} fill="#D1FAE5" fontSize={20} fontFamily="monospace">
          NO WINDOWS • HELMET
        </text>
        <text x={845} y={702} fill="#D1FAE5" fontSize={20} fontFamily="monospace">
          MATTRESS • BOOTS
        </text>

        {/* Debris projectile arrows hitting outer walls */}
        {[380, 520, 680].map((y, idx) => (
          <line
            key={y}
            x1={120 + ((localFrame * 8 + idx * 55) % 120)}
            y1={y}
            x2={350}
            y2={y}
            stroke="#EF4444"
            strokeWidth={6}
            strokeLinecap="round"
          />
        ))}
      </svg>
    </AbsoluteFill>
  );
};

const PressureDropGraph: React.FC<{ beat: SurvivalBeat; localFrame: number }> = ({
  beat,
  localFrame,
}) => {
  const prog = Math.min(1, localFrame / 90);
  const pts = [
    [180, 320],
    [450, 338],
    [700, 385],
    [940, 495],
    [1180, 685],
    [1400, 775],
    [1640, 760],
  ];
  const visibleCount = Math.max(2, Math.round(prog * pts.length));
  const poly = pts
    .slice(0, visibleCount)
    .map((p) => p.join(","))
    .join(" ");

  return (
    <AbsoluteFill style={{ background: "#0B111A" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <text x={110} y={185} fill="#F3F4F6" fontSize={44} fontWeight={900} fontFamily="sans-serif">
          TELEMETRY • BAROMETRIC CLIFF &amp; HAZARD ZONES
        </text>
        <text x={110} y={228} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          CURRENT CORE PRESSURE: {beat.hud.pressure_mb} MB | WIND: {beat.hud.wind_mph} MPH
        </text>
        <line x1={180} y1={820} x2={1700} y2={820} stroke="#334155" strokeWidth={4} />
        <line x1={180} y1={280} x2={180} y2={820} stroke="#334155" strokeWidth={4} />
        <polyline
          points={poly}
          fill="none"
          stroke={dangerColor(beat.hud.danger_level)}
          strokeWidth={8}
          strokeLinejoin="round"
        />
        <text x={195} y={310} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          1008 mb (NORMAL)
        </text>
        <text x={1230} y={760} fill="#FCA5A5" fontSize={32} fontWeight={900} fontFamily="monospace">
          918 mb (EF5 CORE)
        </text>
      </svg>
    </AbsoluteFill>
  );
};

const VesuviusPlumeMap: React.FC<{ beat: SurvivalBeat; localFrame: number }> = ({
  beat,
  localFrame,
}) => {
  const pulse = 0.75 + 0.25 * Math.sin(localFrame * 0.22);
  const drift = Math.min(180, localFrame * 0.65);
  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 42% 45%, #2B1A16 0%, #0B111A 78%)",
      }}
    >
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        {Array.from({ length: 16 }).map((_, i) => (
          <line key={`vx${i}`} x1={i * 128} y1={0} x2={i * 128} y2={1080} stroke="rgba(245,158,11,0.06)" strokeWidth={1} />
        ))}
        {Array.from({ length: 9 }).map((_, i) => (
          <line key={`hy${i}`} x1={0} y1={i * 128} x2={1920} y2={i * 128} stroke="rgba(245,158,11,0.06)" strokeWidth={1} />
        ))}
        {/* Bay of Naples coastline curve (full-bleed so border never cuts footer text) */}
        <path d="M 0 760 Q 480 680 760 760 T 1340 830 Q 1600 860 1920 780 L 1920 1080 L 0 1080 Z" fill="rgba(30,58,95,0.45)" stroke="#38BDF8" strokeWidth={3} />
        <text x={320} y={890} fill="#7DD3FC" fontSize={28} fontWeight={800} fontFamily="monospace">
          BAY OF NAPLES
        </text>
        {/* SE Ashfall Plume Cone */}
        <path
          d={`M 760 360 Q ${1060 + drift * 0.4} 520 ${1560 + drift * 0.5} 790 L ${1280 + drift * 0.3} 900 Q 980 660 720 400 Z`}
          fill="rgba(220,38,38,0.28)"
          stroke="#F59E0B"
          strokeWidth={4}
          strokeDasharray="14 10"
        />
        <text x={1195} y={530} fill="#FCD34D" fontSize={26} fontWeight={900} fontFamily="monospace">
          SE WIND PLUME (6 IN/HR)
        </text>
        {/* Mount Vesuvius Peak */}
        <circle cx={740} cy={380} r={44 * pulse} fill="rgba(220,38,38,0.35)" stroke="#DC2626" strokeWidth={4} />
        <circle cx={740} cy={380} r={16} fill="#F59E0B" />
        <text x={555} y={325} fill="#FCA5A5" fontSize={32} fontWeight={900} fontFamily="monospace">
          MT. VESUVIUS • 20 MI COLUMN
        </text>
        {/* Herculaneum (West - clear initially, Surge S1 night) */}
        <circle cx={585} cy={565} r={14} fill="#38BDF8" />
        <text x={215} y={575} fill="#BAE6FD" fontSize={26} fontWeight={800} fontFamily="monospace">
          HERCULANEUM (4 MI W)
        </text>
        {/* Pompeii (SE - direct fallout cone) */}
        <circle cx={1045} cy={595} r={20} fill="#DC2626" />
        <circle cx={1045} cy={595} r={32 + (localFrame % 30)} fill="none" stroke="#DC2626" strokeWidth={3} opacity={1 - (localFrame % 30) / 30} />
        <text x={1082} y={605} fill="#F3F4F6" fontSize={30} fontWeight={900} fontFamily="monospace">
          POMPEII (6 MI SE) • YOU
        </text>
        {/* Escape Routes South */}
        <path d="M 1045 615 Q 1020 735 960 805" fill="none" stroke="#10B981" strokeWidth={7} strokeDasharray="16 8" />
        <path d="M 1065 615 Q 1210 680 1335 760" fill="none" stroke="#10B981" strokeWidth={6} strokeDasharray="14 8" />
        <text x={715} y={795} fill="#6EE7B7" fontSize={25} fontWeight={900} fontFamily="monospace">
          ✓ PORTA STABIA / NOCERA EXIT
        </text>
      </svg>
      <div
        style={{
          position: "absolute",
          bottom: 120,
          left: 110,
          right: 110,
          display: "flex",
          justifyContent: "space-between",
          borderTop: "2px solid rgba(245,158,11,0.35)",
          paddingTop: 14,
          fontFamily: "monospace",
          fontSize: 22,
          color: PALETTE.text,
        }}
      >
        <span>ERUPTION PLUME TELEMETRY • {beat.act_title}</span>
        <span style={{ color: PALETTE.amber }}>SOURCE: SIGURDSSON ET AL. / USGS</span>
      </div>
    </AbsoluteFill>
  );
};

const PumiceRoofLoadDiagram: React.FC<{ beat: SurvivalBeat; localFrame: number }> = ({
  beat,
  localFrame,
}) => {
  const pileH = Math.min(130, 35 + localFrame * 0.9);
  const sag = Math.min(28, localFrame * 0.25);
  return (
    <AbsoluteFill style={{ background: "#0B111A" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <text x={110} y={185} fill="#F3F4F6" fontSize={44} fontWeight={900} fontFamily="sans-serif">
          PHASE 1 • PUMICE ROOF LOAD &amp; DOOR-SEAL TRAP
        </text>
        <text x={110} y={228} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          4–8 FT ACCUMULATION EXCEEDS 400+ LBS/SQ FT — ~38% OF POMPEII VICTIMS
        </text>
        {/* Ground */}
        <rect x={160} y={810} width={1600} height={120} fill="#162231" stroke="#334155" strokeWidth={3} />
        {/* Stone Roman Domus */}
        <rect x={520} y={450} width={760} height={360} fill="#111827" stroke="#9CA3AF" strokeWidth={8} />
        {/* Sagging Roof */}
        <path
          d={`M 480 450 Q 900 ${390 + sag} 1320 450`}
          fill="none"
          stroke={sag > 14 ? "#DC2626" : "#F59E0B"}
          strokeWidth={14}
        />
        {/* Pumice Load on Roof */}
        <path
          d={`M 485 ${448 - pileH * 0.35} Q 900 ${380 - pileH + sag} 1315 ${448 - pileH * 0.35} L 1315 450 Q 900 ${390 + sag} 485 450 Z`}
          fill="rgba(148,163,184,0.82)"
        />
        <text x={715} y={320} fill="#FCA5A5" fontSize={30} fontWeight={900} fontFamily="monospace">
          DEAD LOAD: 400+ LBS/SQ FT
        </text>
        {/* Sealed Inward Door on Left */}
        <rect x={495} y={640} width={38} height={170} fill="#78350F" stroke="#F59E0B" strokeWidth={4} />
        <path d="M 320 810 L 495 660 L 495 810 Z" fill="rgba(148,163,184,0.78)" />
        <text x={180} y={635} fill="#FCA5A5" fontSize={26} fontWeight={900} fontFamily="monospace">
          ✕ DOOR JAMMED
        </text>
        <text x={180} y={668} fill="#CBD5E1" fontSize={20} fontFamily="monospace">
          (OPENS INWARD)
        </text>
        {/* Upper Window Escape on Right */}
        <rect x={1255} y={495} width={44} height={95} fill="#10B981" stroke="#6EE7B7" strokeWidth={4} />
        <path d="M 1299 585 Q 1420 570 1560 810 L 1299 810 Z" fill="rgba(148,163,184,0.58)" />
        <text x={1350} y={530} fill="#6EE7B7" fontSize={28} fontWeight={900} fontFamily="monospace">
          ✓ UPPER WINDOW EXIT
        </text>
        <text x={1350} y={566} fill="#D1FAE5" fontSize={22} fontFamily="monospace">
          ASH: {beat.hud.metric_b_value || "5.0 FT"}
        </text>
      </svg>
    </AbsoluteFill>
  );
};

const PyroclasticSurgeDiagram: React.FC<{ beat: SurvivalBeat; localFrame: number }> = ({
  beat,
  localFrame,
}) => {
  const waveX = Math.min(1240, 260 + localFrame * 11);
  return (
    <AbsoluteFill style={{ background: "#0B111A" }}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <text x={110} y={185} fill="#F3F4F6" fontSize={44} fontWeight={900} fontFamily="sans-serif">
          PHASE 2 • PYROCLASTIC SURGE S4 &amp; 17-MIN CLOUD
        </text>
        <text x={110} y={228} fill="#9CA3AF" fontSize={24} fontFamily="monospace">
          500°F+ SUPERHEATED ASH WAVE — ~62% OF POMPEII VICTIMS (NOT LAVA!)
        </text>
        {/* Volcano slope */}
        <path d="M 100 340 L 420 520 L 920 710 L 1820 790 L 1820 940 L 100 940 Z" fill="#162231" stroke="#334155" strokeWidth={4} />
        {/* Moving Surge Cloud */}
        <path
          d={`M 180 390 Q ${waveX * 0.55} 470 ${waveX} 690 L 180 710 Z`}
          fill="rgba(220,38,38,0.42)"
          stroke="#F59E0B"
          strokeWidth={5}
        />
        <text x={190} y={640} fill="#FDE68A" fontSize={32} fontWeight={900} fontFamily="monospace">
          480–570°F • 60–100+ MPH
        </text>
        {/* Pompeii Walls */}
        <rect x={1080} y={655} width={170} height={85} fill="#1F2937" stroke="#9CA3AF" strokeWidth={4} />
        <text x={1095} y={630} fill="#FCA5A5" fontSize={24} fontWeight={900} fontFamily="monospace">
          POMPEII
        </text>
        {/* 17-min bar */}
        <rect x={180} y={845} width={1420} height={44} rx={12} fill="#1F2937" stroke="#475569" strokeWidth={3} />
        <rect x={180} y={845} width={Math.min(1420, (1420 * (localFrame % 180)) / 180)} height={44} rx={12} fill="#DC2626" />
        <text x={205} y={877} fill="#FFFFFF" fontSize={24} fontWeight={900} fontFamily="monospace">
          LETHAL FINE-ASH BLANKET DURATION: 17 MINUTES (DELLINO ET AL. 2021) • {beat.hud.metric_a_value || "570 °F"}
        </text>
      </svg>
    </AbsoluteFill>
  );
};

const ChecklistScorecard: React.FC<{ beat: SurvivalBeat; plan: SurvivalEpisodePlan }> = ({
  beat,
  plan,
}) => {
  const rules =
    plan.debrief_rules && plan.debrief_rules.length > 0
      ? plan.debrief_rules
      : [
          "NEVER hide under a highway overpass (Venturi wind tunnel)",
          "IGNORE windows — get to interior shelter immediately",
          "LOWEST floor, center room, maximum wall layers",
          "HELMET on skull + HARD-SOLED boots before impact",
          "ZERO flames, zero downed-line puddles after passing",
        ];
  const initOdds = plan.initial_odds_pct ?? 11;
  const heading = plan.debrief_title || "5-RULE EF5 POCKET SURVIVAL PROTOCOL";
  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(135deg, #0B111A 0%, #111827 65%, #0F2922 100%)",
        padding: "160px 120px 120px 120px",
        justifyContent: "center",
      }}
    >
      <div style={{ display: "flex", gap: 60, alignItems: "center" }}>
        <div
          style={{
            minWidth: 380,
            padding: "46px 36px",
            borderRadius: 24,
            background: "rgba(16,185,129,0.12)",
            border: "3px solid #10B981",
            textAlign: "center",
          }}
        >
          <div style={{ color: "#6EE7B7", fontSize: 22, fontFamily: "monospace", fontWeight: 700 }}>
            FINAL SURVIVAL ODDS
          </div>
          <div style={{ color: "#10B981", fontSize: 132, fontWeight: 900, lineHeight: 1.05 }}>
            {beat.hud.survival_odds_pct}%
          </div>
          <div style={{ color: "#D1FAE5", fontSize: 24, fontFamily: "monospace" }}>
            {initOdds}% INITIAL → {beat.hud.survival_odds_pct}% CLEARED
          </div>
        </div>

        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 22 }}>
          <div style={{ color: "#F3F4F6", fontSize: 38, fontWeight: 900 }}>
            {heading}
          </div>
          {rules.map((r, i) => (
            <div
              key={i}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 20,
                padding: "18px 26px",
                borderRadius: 14,
                background: "rgba(17,24,39,0.88)",
                border: "1px solid rgba(16,185,129,0.45)",
                fontSize: 26,
                color: "#F3F4F6",
                fontWeight: 600,
              }}
            >
              <span style={{ color: "#10B981", fontWeight: 900, fontFamily: "monospace" }}>
                0{i + 1}
              </span>
              <span>{r}</span>
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/*  Layer 5: Decision Fork Interactive Cards                          */
/* ------------------------------------------------------------------ */
const DecisionForkOverlay: React.FC<{
  fork: SurvivalDecisionFork;
  localFrame: number;
  fps: number;
}> = ({ fork, localFrame, fps }) => {
  const pop = spring({ frame: localFrame, fps, config: { damping: 14, stiffness: 120 } });
  const isReveal = fork.reveal_phase === "reveal";

  const cardStyle = (outcome: string): React.CSSProperties => {
    const borderCol = isReveal
      ? outcome === "SURVIVE"
        ? PALETTE.emerald
        : PALETTE.crimson
      : "rgba(245,158,11,0.65)";
    const bgCol = isReveal
      ? outcome === "SURVIVE"
        ? "rgba(6,78,59,0.85)"
        : "rgba(127,29,29,0.85)"
      : "rgba(17,24,39,0.92)";
    return {
      flex: 1,
      padding: "32px 36px",
      borderRadius: 20,
      background: bgCol,
      border: `4px solid ${borderCol}`,
      boxShadow: "0 20px 50px rgba(0,0,0,0.55)",
      transform: `scale(${0.92 + 0.08 * pop})`,
    };
  };

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        padding: "0 110px 115px 110px",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          marginBottom: 18,
          display: "inline-flex",
          alignSelf: "flex-start",
          padding: "10px 22px",
          borderRadius: 999,
          background: isReveal ? "rgba(17,24,39,0.95)" : PALETTE.amber,
          color: isReveal ? PALETTE.amber : "#0B111A",
          fontFamily: "monospace",
          fontSize: 22,
          fontWeight: 900,
          letterSpacing: 1.4,
        }}
      >
        {fork.title}
      </div>
      <div style={{ display: "flex", gap: 36 }}>
        {[fork.choice_a, fork.choice_b].map((ch) => (
          <div key={ch.label} style={cardStyle(ch.outcome)}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <span
                style={{
                  fontFamily: "monospace",
                  fontSize: 28,
                  fontWeight: 900,
                  color: PALETTE.amber,
                }}
              >
                CHOICE {ch.label}
              </span>
              {isReveal && (
                <span
                  style={{
                    padding: "6px 18px",
                    borderRadius: 8,
                    background: ch.outcome === "SURVIVE" ? PALETTE.emerald : PALETTE.crimson,
                    color: "#FFFFFF",
                    fontFamily: "monospace",
                    fontSize: 24,
                    fontWeight: 900,
                  }}
                >
                  {ch.outcome === "SURVIVE" ? "✓ SURVIVE" : "✕ FATAL"}
                </span>
              )}
            </div>
            <div style={{ fontSize: 30, fontWeight: 800, color: PALETTE.text, lineHeight: 1.3 }}>
              {ch.text}
            </div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/*  Layer 1: Visual Backdrop (Real MP4/PNG OR Tactical Briefing Plate)*/
/* ------------------------------------------------------------------ */
const BeatVisualStage: React.FC<{
  beat: SurvivalBeat;
  plan: SurvivalEpisodePlan;
  localFrame: number;
  durFrames: number;
}> = ({ beat, plan, localFrame, durFrames }) => {
  const zoom = interpolate(localFrame, [0, Math.max(1, durFrames)], [1.0, 1.07], {
    extrapolateRight: "clamp",
  });
  const shakeAmt = beat.hud.wind_mph >= 170 ? 2.5 : beat.hud.wind_mph >= 120 ? 1.1 : 0;
  const sx = shakeAmt * Math.sin(localFrame * 1.9);
  const sy = shakeAmt * Math.cos(localFrame * 2.3);

  // Pure-code HUD cutaways
  if (beat.visual_tier === "remotion_hud") {
    if (beat.hud_widget === "radar_map") {
      return <DopplerRadarMap beat={beat} localFrame={localFrame} />;
    }
    if (beat.hud_widget === "cross_section_overpass") {
      return <VenturiOverpassDiagram localFrame={localFrame} />;
    }
    if (beat.hud_widget === "house_floorplan") {
      return <HouseShelterFloorplan localFrame={localFrame} />;
    }
    if (beat.hud_widget === "pressure_drop") {
      return <PressureDropGraph beat={beat} localFrame={localFrame} />;
    }
    if (beat.hud_widget === "vesuvius_plume_map") {
      return <VesuviusPlumeMap beat={beat} localFrame={localFrame} />;
    }
    if (beat.hud_widget === "pumice_roof_load") {
      return <PumiceRoofLoadDiagram beat={beat} localFrame={localFrame} />;
    }
    if (beat.hud_widget === "pyroclastic_surge_wave") {
      return <PyroclasticSurgeDiagram beat={beat} localFrame={localFrame} />;
    }
    if (beat.hud_widget === "checklist_scorecard") {
      return <ChecklistScorecard beat={beat} plan={plan} />;
    }
  }

  // Real Flow/Wan Video or Sliced 16:9 PNG if present
  if (beat.resolved_media_rel) {
    const src = staticFile(beat.resolved_media_rel);
    if (beat.resolved_media_kind === "video") {
      const playbackRate = 0.85;
      const rawVidSec = beat.resolved_media_duration_sec || 4.8;
      const vidFrames = Math.max(30, Math.floor((rawVidSec / playbackRate) * 30) - 2);
      return (
        <AbsoluteFill style={{ transform: `translate(${sx}px, ${sy}px)` }}>
          <Loop durationInFrames={vidFrames}>
            <OffthreadVideo
              src={src}
              muted
              playbackRate={playbackRate}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </Loop>
        </AbsoluteFill>
      );
    }
    return (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <Img
          src={src}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${zoom}) translate(${sx}px, ${sy}px)`,
          }}
        />
      </AbsoluteFill>
    );
  }

  // High-contrast Dark Graphic-Novel Tactical Briefing Canvas (zero Flow credits preview!)
  const accent = dangerColor(beat.hud.danger_level);
  const bgShift = interpolate(localFrame, [0, Math.max(1, durFrames)], [0, 24], {
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at ${58 - bgShift * 0.3}% 38%, #1E3A5F 0%, #101A28 48%, #0B111A 95%)`,
        transform: `translate(${sx}px, ${sy}px)`,
      }}
    >
      {/* Subtle rotating vortex ring graphic */}
      <svg width={1920} height={1080} style={{ position: "absolute", opacity: 0.3 }}>
        <defs>
          <radialGradient id="vortexGlow">
            <stop offset="0%" stopColor={accent} stopOpacity="0.45" />
            <stop offset="100%" stopColor="#0B111A" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx={1280} cy={460} r={420} fill="url(#vortexGlow)" />
        {[120, 210, 310, 420].map((r, idx) => (
          <ellipse
            key={r}
            cx={1280}
            cy={460}
            rx={r}
            ry={r * 0.42}
            fill="none"
            stroke={idx % 2 === 0 ? accent : "#38BDF8"}
            strokeWidth={2}
            strokeDasharray="18 22"
            transform={`rotate(${localFrame * (0.4 + idx * 0.15) - 12} 1280 460)`}
          />
        ))}
        {/* Minimal silhouette ground horizon */}
        <path
          d="M 0 790 L 320 790 L 355 710 L 460 710 L 495 790 L 1920 790 L 1920 1080 L 0 1080 Z"
          fill="#070B11"
        />
      </svg>

      {/* Broadcast Tactical HUD Card (ZERO internal beat_id / visual_tier / visual_prompt text!) */}
      {(() => {
        const isFork = Boolean(beat.decision_fork);
        const oddsPct = Math.max(0, Math.min(100, Number(beat.hud.survival_odds_pct || 0)));
        const oddsCol =
          oddsPct >= 65 ? PALETTE.emerald : oddsPct >= 35 ? PALETTE.amber : PALETTE.crimson;
        if (isFork) {
          return (
            <div
              style={{
                position: "absolute",
                left: 110,
                right: 110,
                top: 215,
                padding: "36px 46px",
                borderRadius: 20,
                borderLeft: `8px solid ${accent}`,
                background: "rgba(11,17,26,0.76)",
                border: "1px solid rgba(245,158,11,0.35)",
                boxShadow: "0 24px 60px rgba(0,0,0,0.48)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 16,
                  marginBottom: 16,
                }}
              >
                <span
                  style={{
                    padding: "6px 16px",
                    borderRadius: 999,
                    background: "rgba(245,158,11,0.16)",
                    border: `2px solid ${PALETTE.amber}`,
                    fontFamily: "monospace",
                    fontSize: 18,
                    fontWeight: 900,
                    color: PALETTE.amber,
                    letterSpacing: 1.6,
                  }}
                >
                  TACTICAL DECISION POINT • TIME FROZEN
                </span>
                <span
                  style={{
                    fontFamily: "monospace",
                    fontSize: 18,
                    fontWeight: 700,
                    color: "#CBD5E1",
                    letterSpacing: 1.4,
                  }}
                >
                  {beat.act_title}
                </span>
              </div>
              <div
                style={{
                  fontSize: 54,
                  fontWeight: 900,
                  color: PALETTE.text,
                  letterSpacing: 0.8,
                  lineHeight: 1.15,
                  marginBottom: 28,
                }}
              >
                WHAT IS YOUR NEXT MOVE?
              </div>
              <div
                style={{
                  display: "flex",
                  gap: 32,
                  alignItems: "center",
                  fontFamily: "monospace",
                  fontSize: 22,
                  fontWeight: 800,
                  marginBottom: 14,
                }}
              >
                <span style={{ color: accent }}>
                  {beat.hud.metric_a_label || "WIND"}: {beat.hud.metric_a_value || `${beat.hud.wind_mph} MPH`}
                </span>
                <span style={{ color: "#38BDF8" }}>
                  {beat.hud.metric_b_label || "PRESSURE"}: {beat.hud.metric_b_value || `${beat.hud.pressure_mb} MB`}
                </span>
                <span style={{ color: oddsCol }}>CURRENT ODDS: {oddsPct}%</span>
              </div>
              <div
                style={{
                  width: "100%",
                  height: 14,
                  borderRadius: 999,
                  background: "rgba(255,255,255,0.1)",
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${oddsPct}%`,
                    height: "100%",
                    borderRadius: 999,
                    background: oddsCol,
                  }}
                />
              </div>
            </div>
          );
        }
        return (
          <div
            style={{
              position: "absolute",
              left: 110,
              right: 110,
              top: 245,
              padding: "46px 52px",
              borderRadius: 24,
              background: "rgba(11,17,26,0.78)",
              border: `2px solid ${accent}`,
              boxShadow: "0 28px 70px rgba(0,0,0,0.52)",
            }}
          >
            <div style={{ marginBottom: 18 }}>
              <span
                style={{
                  display: "inline-block",
                  padding: "7px 18px",
                  borderRadius: 999,
                  background: "rgba(220,38,38,0.18)",
                  border: `2px solid ${accent}`,
                  fontFamily: "monospace",
                  fontSize: 19,
                  fontWeight: 900,
                  color: accent,
                  letterSpacing: 1.8,
                }}
              >
                LIVE THREAT TELEMETRY • {beat.act_title}
              </span>
            </div>
            <div
              style={{
                fontSize: 60,
                fontWeight: 900,
                color: PALETTE.text,
                letterSpacing: 1.0,
                lineHeight: 1.12,
                marginBottom: 42,
              }}
            >
              {beat.hud.clock_label}
            </div>
            <div style={{ display: "flex", gap: 28 }}>
              {[
                {
                  label: beat.hud.metric_a_label ? `PEAK ${beat.hud.metric_a_label}` : "PEAK WIND SPEED",
                  val: beat.hud.metric_a_value || `${beat.hud.wind_mph} MPH`,
                  col: accent,
                  barPct: Math.min(100, Math.max(12, (beat.hud.wind_mph / 220) * 100)),
                },
                {
                  label: beat.hud.metric_b_label || "BAROMETRIC PRESSURE",
                  val: beat.hud.metric_b_value || `${beat.hud.pressure_mb} MB`,
                  col: "#38BDF8",
                  barPct: beat.hud.metric_b_label
                    ? 72
                    : Math.min(100, Math.max(8, ((1020 - beat.hud.pressure_mb) / 110) * 100)),
                },
                {
                  label: "SURVIVAL ODDS",
                  val: `${oddsPct}%`,
                  col: oddsCol,
                  barPct: oddsPct,
                },
              ].map((card) => (
                <div
                  key={card.label}
                  style={{
                    flex: 1,
                    padding: "28px 32px",
                    borderRadius: 18,
                    background: "rgba(17,24,39,0.92)",
                    border: `2px solid ${card.col}`,
                  }}
                >
                  <div
                    style={{
                      fontFamily: "monospace",
                      fontSize: 17,
                      fontWeight: 800,
                      color: PALETTE.muted,
                      letterSpacing: 1.5,
                      marginBottom: 12,
                    }}
                  >
                    {card.label}
                  </div>
                  <div
                    style={{
                      fontFamily: "monospace",
                      fontSize: 54,
                      fontWeight: 900,
                      color: card.col,
                      lineHeight: 1.05,
                      marginBottom: 18,
                    }}
                  >
                    {card.val}
                  </div>
                  <div
                    style={{
                      width: "100%",
                      height: 10,
                      borderRadius: 999,
                      background: "rgba(255,255,255,0.1)",
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        width: `${card.barPct}%`,
                        height: "100%",
                        borderRadius: 999,
                        background: card.col,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        );
      })()}
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/*  Layer 4: Persistent Tactical Survival Telemetry HUD               */
/* ------------------------------------------------------------------ */
const SurvivalHudBar: React.FC<{
  beat: SurvivalBeat;
  locationLabel: string;
  progressPct: number;
}> = ({ beat, locationLabel, progressPct }) => {
  const dc = dangerColor(beat.hud.danger_level);
  const oddsColor =
    beat.hud.survival_odds_pct >= 65
      ? PALETTE.emerald
      : beat.hud.survival_odds_pct >= 35
      ? PALETTE.amber
      : PALETTE.crimson;

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {/* Top Act Progress Bar */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 6,
          background: "rgba(255,255,255,0.08)",
        }}
      >
        <div
          style={{
            width: `${Math.min(100, Math.max(0, progressPct))}%`,
            height: "100%",
            background: dc,
          }}
        />
      </div>

      {/* Top-Left Brand + Clock */}
      <div
        style={{
          position: "absolute",
          top: 34,
          left: 48,
          display: "flex",
          flexDirection: "column",
          gap: 6,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <span
            style={{
              padding: "5px 12px",
              borderRadius: 6,
              background: dc,
              color: "#FFFFFF",
              fontFamily: "monospace",
              fontWeight: 900,
              fontSize: 16,
              letterSpacing: 1.5,
            }}
          >
            {beat.hud.danger_level}
          </span>
          <span
            style={{
              fontFamily: "monospace",
              fontWeight: 800,
              fontSize: 19,
              color: PALETTE.text,
              letterSpacing: 1.2,
              textShadow: "0 2px 8px rgba(0,0,0,0.8)",
            }}
          >
            ZERO HOUR • {locationLabel}
          </span>
        </div>
        <div
          style={{
            fontFamily: "monospace",
            fontWeight: 900,
            fontSize: 28,
            color: PALETTE.amber,
            letterSpacing: 1.5,
            textShadow: "0 2px 10px rgba(0,0,0,0.85)",
          }}
        >
          {beat.hud.clock_label}
        </div>
      </div>

      {/* Top-Right Telemetry Gauge Cluster */}
      <div
        style={{
          position: "absolute",
          top: 30,
          right: 48,
          display: "flex",
          gap: 14,
        }}
      >
        {[
          {
            label: beat.hud.metric_a_label || "WIND",
            val: beat.hud.metric_a_value || `${beat.hud.wind_mph} MPH`,
            col: dc,
          },
          {
            label: beat.hud.metric_b_label || "PRESSURE",
            val: beat.hud.metric_b_value || `${beat.hud.pressure_mb} MB`,
            col: "#38BDF8",
          },
          { label: "SURVIVAL ODDS", val: `${beat.hud.survival_odds_pct}%`, col: oddsColor },
        ].map((g) => (
          <div
            key={g.label}
            style={{
              padding: "10px 18px",
              borderRadius: 10,
              background: "rgba(11,17,26,0.82)",
              border: `2px solid ${g.col}`,
              minWidth: 146,
              textAlign: "right",
            }}
          >
            <div style={{ fontFamily: "monospace", fontSize: 13, color: PALETTE.muted, fontWeight: 700 }}>
              {g.label}
            </div>
            <div style={{ fontFamily: "monospace", fontSize: 26, color: g.col, fontWeight: 900 }}>
              {g.val}
            </div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

/* ------------------------------------------------------------------ */
/*  Beat Scene Wrapper                                                */
/* ------------------------------------------------------------------ */
const BeatScene: React.FC<{
  beat: SurvivalBeat;
  plan: SurvivalEpisodePlan;
  locationLabel: string;
  progressPct: number;
  burnSubtitles: boolean;
}> = ({ beat, plan, locationLabel, progressPct, burnSubtitles }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  return (
    <AbsoluteFill style={{ background: PALETTE.bg, fontFamily: "'Segoe UI', Arial, sans-serif" }}>
      <BeatVisualStage beat={beat} plan={plan} localFrame={frame} durFrames={durationInFrames} />
      <StormParticles windMph={beat.hud.wind_mph} />
      <SurvivalHudBar
        beat={beat}
        locationLabel={locationLabel}
        progressPct={progressPct}
      />
      {beat.eyewitness_quote && !beat.decision_fork && (
        <div
          style={{
            position: "absolute",
            left: 110,
            bottom: 84,
            maxWidth: 1120,
            padding: "26px 36px",
            borderRadius: "0 16px 16px 0",
            borderLeft: `6px solid ${PALETTE.amber}`,
            background: "rgba(11,17,26,0.88)",
            boxShadow: "0 20px 48px rgba(0,0,0,0.55)",
          }}
        >
          <div style={{ fontSize: 30, fontStyle: "italic", fontWeight: 700, color: PALETTE.text, lineHeight: 1.35, marginBottom: 10 }}>
            &ldquo;{beat.eyewitness_quote.quote}&rdquo;
          </div>
          <div style={{ fontFamily: "monospace", fontSize: 18, fontWeight: 800, color: PALETTE.amber, letterSpacing: 1.2 }}>
            — {beat.eyewitness_quote.attribution.toUpperCase()}
          </div>
        </div>
      )}
      {beat.decision_fork && (
        <DecisionForkOverlay fork={beat.decision_fork} localFrame={frame} fps={fps} />
      )}
      {burnSubtitles && !beat.decision_fork && (
        <div
          style={{
            position: "absolute",
            bottom: 48,
            left: 140,
            right: 140,
            textAlign: "center",
          }}
        >
          <span
            style={{
              display: "inline-block",
              padding: "10px 24px",
              borderRadius: 10,
              background: "rgba(7,11,17,0.82)",
              color: "#F9FAFB",
              fontSize: 30,
              fontWeight: 700,
              lineHeight: 1.32,
            }}
          >
            {beat.narration_en}
          </span>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const SurvivalDocMaster16x9: React.FC<SurvivalDocMasterProps> = ({
  plan,
  audioMasterRel,
  burnSubtitles = false,
  startSec = 0,
  endSec,
}) => {
  const { fps } = useVideoConfig();
  const totalDur = plan.total_duration_sec || 60;
  const effEnd = endSec !== undefined ? endSec : totalDur;
  const visibleBeats = (plan.beats || []).filter((bt) => {
    const s = bt.actual_start_sec ?? 0;
    const e = bt.actual_end_sec ?? s + (bt.actual_duration_sec ?? 6);
    return e > startSec && s < effEnd;
  });

  return (
    <AbsoluteFill style={{ background: PALETTE.bg, fontFamily: "'Segoe UI', Arial, sans-serif" }}>
      {audioMasterRel && (
        <Audio
          src={staticFile(audioMasterRel)}
          startFrom={Math.max(0, Math.round(startSec * fps))}
        />
      )}
      {visibleBeats.map((bt) => {
        const s = Math.max(startSec, bt.actual_start_sec ?? 0);
        const e = Math.min(effEnd, bt.actual_end_sec ?? s + (bt.actual_duration_sec ?? 6));
        const fromF = Math.max(0, Math.round((s - startSec) * fps));
        const durF = Math.max(12, Math.round((e - s) * fps));
        const prog = ((bt.actual_start_sec ?? 0) / Math.max(1, totalDur)) * 100;
        return (
          <Sequence key={bt.beat_id} from={fromF} durationInFrames={durF}>
            <BeatScene
              beat={bt}
              plan={plan}
              locationLabel={plan.location_label || "US DISASTER SIM"}
              progressPct={prog}
              burnSubtitles={burnSubtitles}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
