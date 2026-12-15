import React from "react";

export default function ProfileChart({ profile }) {
  if (!profile || !profile.values || profile.values.length === 0) {
    return <div className="empty-box">Sem perfil ΔE(x) disponível.</div>;
  }

  const vals = profile.values;
  const n = vals.length;
  const maxVal = Math.max(...vals, profile.threshold * 1.25, 10);
  const w = 520;
  const h = 210;
  const padL = 38;
  const padR = 14;
  const padT = 16;
  const padB = 28;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const xOf = (i) => padL + (i / Math.max(n - 1, 1)) * plotW;
  const yOf = (v) => padT + plotH - (v / maxVal) * plotH;

  const points = vals.map((v, i) => `${xOf(i).toFixed(1)},${yOf(v).toFixed(1)}`).join(" ");
  const thrY = yOf(profile.threshold);

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="profile-svg" role="img" aria-label="Perfil longitudinal ΔE(x)">
      {/* Grade horizontal */}
      {[0, 0.25, 0.5, 0.75, 1].map((t) => {
        const y = padT + plotH * (1 - t);
        const label = (maxVal * t).toFixed(0);
        return (
          <g key={t}>
            <line x1={padL} y1={y} x2={w - padR} y2={y} stroke="#e2e8f0" strokeWidth="1" />
            <text x={padL - 6} y={y + 3} fontSize="10" fill="#64748b" textAnchor="end">
              {label}
            </text>
          </g>
        );
      })}

      {/* Regiões das faixas detectadas */}
      {profile.bands.map((b) => {
        const bx = xOf(b.x_start);
        const bw = Math.max(3, xOf(b.x_end) - bx);
        return (
          <g key={`${b.index}-${b.x_start}`}>
            <rect x={bx} y={padT} width={bw} height={plotH} fill="#22c55e" opacity="0.22" />
            <text
              x={bx + bw / 2}
              y={padT + 11}
              fontSize="10"
              fontWeight="700"
              fill="#15803d"
              textAnchor="middle"
            >
              F{b.index}
            </text>
          </g>
        );
      })}

      {/* Curva ΔE(x) */}
      <polyline fill="none" stroke="#1d4ed8" strokeWidth="2.2" points={points} />

      {/* Linha de limiar adaptativo */}
      <line
        x1={padL}
        y1={thrY}
        x2={w - padR}
        y2={thrY}
        stroke="#dc2626"
        strokeWidth="1.5"
        strokeDasharray="5 4"
      />
      <text x={w - padR - 4} y={thrY - 5} fontSize="10" fontWeight="600" fill="#dc2626" textAnchor="end">
        Limiar: {profile.threshold}
      </text>

      {/* Eixos */}
      <line x1={padL} y1={padT + plotH} x2={w - padR} y2={padT + plotH} stroke="#94a3b8" strokeWidth="1.2" />
      <text x={padL + plotW / 2} y={h - 6} fontSize="10.5" fill="#475569" textAnchor="middle">
        Posição longitudinal x (pixels)
      </text>
    </svg>
  );
}
