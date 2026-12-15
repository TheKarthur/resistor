import React, { useEffect, useRef, useState } from "react";
import ProfileChart from "./components/ProfileChart.jsx";

const COND_LABELS = {
  clean: "Iluminação neutra controlada",
  rotated: "Rotação + leitura invertida",
  warm_light: "Iluminação quente (amarelada)",
  cool_light: "Iluminação fria (azulada)",
  specular_noisy: "Reflexo especular + ruído",
  hard: "Cenário adverso combinado",
};

export default function App() {
  const [viewMode, setViewMode] = useState("pipeline"); // "pipeline" | "metrics"
  const [datasets, setDatasets] = useState({ commercial: [], synthetic: [], colors: [] });
  const [metrics, setMetrics] = useState(null);
  const [activeTab, setActiveTab] = useState("dataset"); // "dataset" | "custom" | "upload"

  const [datasetKind, setDatasetKind] = useState("commercial");
  const [selectedFile, setSelectedFile] = useState("");
  const [applyWB, setApplyWB] = useState(true);

  // Estado do construtor de resistor personalizado (entrada direta de dados)
  const [numBands, setNumBands] = useState(4);
  const [band1, setBand1] = useState("yellow");
  const [band2, setBand2] = useState("violet");
  const [band3, setBand3] = useState("green");
  const [bandMult, setBandMult] = useState("red");
  const [bandTol, setBandTol] = useState("gold");
  const [angleDeg, setAngleDeg] = useState(0);
  const [flipped180, setFlipped180] = useState(false);
  const [illumination, setIllumination] = useState("neutral");
  const [specular, setSpecular] = useState(0.25);
  const [noiseSigma, setNoiseSigma] = useState(1.5);

  // Upload
  const [uploadedFile, setUploadedFile] = useState(null);

  // Resultado do pipeline
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const lastActionRef = useRef(null);

  useEffect(() => {
    Promise.all([
      fetch("/api/datasets").then((r) => r.json()),
      fetch("/api/metrics").then((r) => r.json()),
    ])
      .then(([ds, mt]) => {
        setDatasets(ds);
        setMetrics(mt);
        if (ds.commercial && ds.commercial.length > 0) {
          const first = ds.commercial[0].filename;
          setSelectedFile(first);
          runDataset("commercial", first, true);
        }
      })
      .catch((err) => setError(`Falha ao conectar à API Python: ${err.message}`));
  }, []);

  async function runDataset(kind, filename, wb = applyWB) {
    if (!filename) return;
    setLoading(true);
    setError("");
    lastActionRef.current = { type: "dataset", kind, filename };
    try {
      const resp = await fetch("/api/recognize-dataset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dataset: kind, filename, apply_white_balance: wb }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Erro no reconhecimento");
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function runCustom(wb = applyWB) {
    setLoading(true);
    setError("");
    const colors =
      numBands === 4
        ? [band1, band2, bandMult, bandTol]
        : [band1, band2, band3, bandMult, bandTol];
    lastActionRef.current = { type: "custom" };
    try {
      const resp = await fetch("/api/generate-and-recognize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          num_bands: numBands,
          colors,
          angle_deg: Number(angleDeg),
          flipped_180: flipped180,
          illumination,
          specular_strength: Number(specular),
          noise_sigma: Number(noiseSigma),
          apply_white_balance: wb,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Erro ao gerar/reconhecer resistor");
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function runUpload(fileObj, wb = applyWB) {
    if (!fileObj) return;
    setLoading(true);
    setError("");
    setUploadedFile(fileObj);
    lastActionRef.current = { type: "upload", fileObj };
    try {
      const form = new FormData();
      form.append("file", fileObj);
      form.append("apply_white_balance", wb ? "true" : "false");
      const resp = await fetch("/api/recognize-upload", {
        method: "POST",
        body: form,
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Erro ao processar upload");
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleToggleWB(checked) {
    setApplyWB(checked);
    const last = lastActionRef.current;
    if (!last) return;
    if (last.type === "dataset") runDataset(last.kind, last.filename, checked);
    else if (last.type === "custom") runCustom(checked);
    else if (last.type === "upload") runUpload(last.fileObj, checked);
  }

  function handleDatasetKindChange(kind) {
    setDatasetKind(kind);
    const list = datasets[kind] || [];
    if (list.length > 0) {
      setSelectedFile(list[0].filename);
      runDataset(kind, list[0].filename, applyWB);
    }
  }

  function stepSample(delta) {
    const list = datasets[datasetKind] || [];
    if (list.length === 0) return;
    const idx = Math.max(0, list.findIndex((x) => x.filename === selectedFile));
    const nxt = (idx + delta + list.length) % list.length;
    setSelectedFile(list[nxt].filename);
    runDataset(datasetKind, list[nxt].filename, applyWB);
  }

  function handleNumBandsChange(nb) {
    setNumBands(nb);
    if (nb === 5 && bandTol === "gold") setBandTol("brown");
    if (nb === 4 && !["gold", "silver", "brown", "red"].includes(bandTol)) setBandTol("gold");
  }

  const colors = datasets.colors || [];
  const firstDigits = colors.filter((c) => c.digit !== null && c.key !== "black");
  const allDigits = colors.filter((c) => c.digit !== null);
  const multipliers = colors.filter((c) => c.multiplier !== null);
  const tolerances = colors.filter((c) => c.tolerance !== null);
  const colorMap = Object.fromEntries(colors.map((c) => [c.key, c]));
  const currentList = datasets[datasetKind] || [];

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1>INF01046 — Reconhecimento de Resistores (IEC 60062)</h1>
          <p className="subtitle">
            UFRGS • Pipeline de Processamento de Imagens Implementado do Zero (Python/NumPy + React.js)
          </p>
        </div>
        <div className="top-actions">
          <div className="view-switch">
            <button
              className={viewMode === "pipeline" ? "view-btn active" : "view-btn"}
              onClick={() => setViewMode("pipeline")}
            >
              🔬 Pipeline ao Vivo
            </button>
            <button
              className={viewMode === "metrics" ? "view-btn active" : "view-btn"}
              onClick={() => setViewMode("metrics")}
            >
              📊 Métricas & Gráficos
            </button>
          </div>
          {metrics?.commercial?.full_acc !== undefined && (
            <div className="kpi-pills">
              <span className="pill pill-green">
                Comercial: {metrics.commercial.full_acc}%
              </span>
              <span className="pill pill-blue">
                Sintético (Ω): {metrics.synthetic?.overall?.resistance_acc}%
              </span>
            </div>
          )}
        </div>
      </header>

      {viewMode === "metrics" ? (
        <main className="metrics-page">
          <div className="metrics-kpis">
            <div className="mkpi">
              <span>Catálogo Comercial (12)</span>
              <strong>{metrics?.commercial?.full_acc ?? "—"}%</strong>
              <small>Acerto completo (Ω + tol.)</small>
            </div>
            <div className="mkpi">
              <span>Benchmark Sintético (60)</span>
              <strong>{metrics?.synthetic?.overall?.resistance_acc ?? "—"}%</strong>
              <small>Acurácia do valor em Ω</small>
            </div>
            <div className="mkpi">
              <span>Classificação de Cores</span>
              <strong>{metrics?.synthetic?.band_color_acc ?? "—"}%</strong>
              <small>{metrics?.synthetic?.total_bands_evaluated ?? 0} faixas avaliadas</small>
            </div>
            <div className="mkpi">
              <span>Tempo Médio</span>
              <strong>{metrics?.synthetic?.overall?.avg_ms ?? "—"} ms</strong>
              <small>Python puro + NumPy</small>
            </div>
          </div>

          <div className="metrics-charts">
            <div className="stage-card">
              <h3>Acurácia por Cenário Experimental (n = 60)</h3>
              <img src="/api/charts/accuracy" alt="Gráfico de acurácia por cenário" className="chart-img" />
            </div>
            <div className="stage-card">
              <h3>Matriz de Confusão — 12 Cores IEC 60062</h3>
              <img src="/api/charts/confusion" alt="Matriz de confusão" className="chart-img" />
            </div>
          </div>

          {metrics?.synthetic?.by_condition && (
            <div className="stage-card">
              <h3>Detalhamento Quantitativo por Cenário</h3>
              <table className="metrics-table">
                <thead>
                  <tr>
                    <th>Cenário Experimental</th>
                    <th>Imagens</th>
                    <th>Contagem</th>
                    <th>Resistência (Ω)</th>
                    <th>Tolerância (%)</th>
                    <th>Completo</th>
                    <th>Tempo Médio</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(metrics.synthetic.by_condition).map(([key, st]) => (
                    <tr key={key}>
                      <td>{COND_LABELS[key] || key}</td>
                      <td>{st.count}</td>
                      <td>{st.band_count_acc}%</td>
                      <td>{st.resistance_acc}%</td>
                      <td>{st.tolerance_acc}%</td>
                      <td><strong>{st.full_acc}%</strong></td>
                      <td>{st.avg_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </main>
      ) : (
        <div className="workspace">
          {/* PAINEL LATERAL DE ENTRADA DE DADOS */}
          <aside className="sidebar">
            <div className="tabs">
              <button
                className={activeTab === "dataset" ? "tab active" : "tab"}
                onClick={() => setActiveTab("dataset")}
              >
                Datasets
              </button>
              <button
                className={activeTab === "custom" ? "tab active" : "tab"}
                onClick={() => setActiveTab("custom")}
              >
                Criar Resistor
              </button>
              <button
                className={activeTab === "upload" ? "tab active" : "tab"}
                onClick={() => setActiveTab("upload")}
              >
                Upload
              </button>
            </div>

            {activeTab === "dataset" && (
              <div className="panel-section">
                <label className="field-label">Conjunto de Imagens</label>
                <div className="segmented">
                  <button
                    className={datasetKind === "commercial" ? "seg active" : "seg"}
                    onClick={() => handleDatasetKindChange("commercial")}
                  >
                    Comercial ({datasets.commercial.length})
                  </button>
                  <button
                    className={datasetKind === "synthetic" ? "seg active" : "seg"}
                    onClick={() => handleDatasetKindChange("synthetic")}
                  >
                    Sintético ({datasets.synthetic.length})
                  </button>
                </div>

                <label className="field-label">Selecionar Amostra</label>
                <select
                  className="select-input"
                  value={selectedFile}
                  onChange={(e) => {
                    setSelectedFile(e.target.value);
                    runDataset(datasetKind, e.target.value, applyWB);
                  }}
                >
                  {currentList.map((item) => (
                    <option key={item.filename} value={item.filename}>
                      {item.filename} — {item.gt_str}
                    </option>
                  ))}
                </select>

                <div className="nav-buttons">
                  <button className="btn-secondary" onClick={() => stepSample(-1)} disabled={loading}>
                    ◀ Anterior
                  </button>
                  <button className="btn-secondary" onClick={() => stepSample(1)} disabled={loading}>
                    Próximo ▶
                  </button>
                </div>
              </div>
            )}

            {activeTab === "custom" && (
              <div className="panel-section">
                <label className="field-label">Número de Faixas</label>
                <div className="segmented">
                  <button
                    className={numBands === 4 ? "seg active" : "seg"}
                    onClick={() => handleNumBandsChange(4)}
                  >
                    4 Faixas (Bege)
                  </button>
                  <button
                    className={numBands === 5 ? "seg active" : "seg"}
                    onClick={() => handleNumBandsChange(5)}
                  >
                    5 Faixas (Azul)
                  </button>
                </div>

                <ColorField label="Faixa 1 (1º Dígito)" value={band1} onChange={setBand1} options={firstDigits} colorMap={colorMap} />
                <ColorField label="Faixa 2 (2º Dígito)" value={band2} onChange={setBand2} options={allDigits} colorMap={colorMap} />
                {numBands === 5 && (
                  <ColorField label="Faixa 3 (3º Dígito)" value={band3} onChange={setBand3} options={allDigits} colorMap={colorMap} />
                )}
                <ColorField label="Multiplicador" value={bandMult} onChange={setBandMult} options={multipliers} colorMap={colorMap} />
                <ColorField label="Tolerância" value={bandTol} onChange={setBandTol} options={tolerances} colorMap={colorMap} />

                <label className="field-label">Iluminação da Cena</label>
                <select
                  className="select-input"
                  value={illumination}
                  onChange={(e) => setIllumination(e.target.value)}
                >
                  <option value="neutral">Neutra (Estúdio)</option>
                  <option value="warm">Quente (Amarelada)</option>
                  <option value="cool">Fria (Azulada)</option>
                </select>

                <div className="slider-row">
                  <span>Ângulo de Rotação</span>
                  <strong>{angleDeg}°</strong>
                </div>
                <input type="range" min="-45" max="45" step="1" value={angleDeg} onChange={(e) => setAngleDeg(Number(e.target.value))} />

                <div className="slider-row">
                  <span>Reflexo Especular</span>
                  <strong>{Number(specular).toFixed(2)}</strong>
                </div>
                <input type="range" min="0" max="0.7" step="0.05" value={specular} onChange={(e) => setSpecular(Number(e.target.value))} />

                <div className="slider-row">
                  <span>Ruído Gaussiano (σ)</span>
                  <strong>{Number(noiseSigma).toFixed(1)}</strong>
                </div>
                <input type="range" min="0" max="10" step="0.5" value={noiseSigma} onChange={(e) => setNoiseSigma(Number(e.target.value))} />

                <label className="checkbox-row">
                  <input type="checkbox" checked={flipped180} onChange={(e) => setFlipped180(e.target.checked)} />
                  <span>Inverter sentido 180° (Dir → Esq)</span>
                </label>

                <button className="btn-primary" onClick={() => runCustom(applyWB)} disabled={loading}>
                  {loading ? "Processando..." : "▶ Gerar e Reconhecer Agora"}
                </button>
              </div>
            )}

            {activeTab === "upload" && (
              <div className="panel-section">
                <label className="dropzone">
                  <input
                    type="file"
                    accept="image/*"
                    hidden
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) runUpload(f, applyWB);
                    }}
                  />
                  <div className="dropzone-icon">📷</div>
                  <div className="dropzone-title">Clique para enviar uma imagem</div>
                  <div className="dropzone-sub">PNG, JPG, WEBP, BMP</div>
                </label>
                {uploadedFile && (
                  <div className="upload-meta">Último arquivo: <strong>{uploadedFile.name}</strong></div>
                )}
              </div>
            )}

            <div className="panel-footer">
              <label className="checkbox-row">
                <input type="checkbox" checked={applyWB} onChange={(e) => handleToggleWB(e.target.checked)} />
                <span>Balanço de Branco (Gray World)</span>
              </label>
              <p className="hint">
                Ative ou desative para comparar o efeito da correção cromática em tempo real.
              </p>
            </div>
          </aside>

          {/* ÁREA PRINCIPAL DE VISUALIZAÇÃO DAS 6 ETAPAS */}
          <main className="main-content">
            {error && <div className="alert-error">{error}</div>}

            {result && (
              <>
                <section className="result-banner">
                  <div className="result-main">
                    <span className="result-tag">VALOR RECONHECIDO</span>
                    <div className="result-value">
                      {result.resistance_str} <span className="tol">{result.tolerance_str}</span>
                    </div>
                    {result.ground_truth && (
                      <div className={result.is_match ? "match-badge ok" : "match-badge fail"}>
                        Esperado: {result.ground_truth} — {result.is_match ? "✓ ACERTO" : "✗ DIVERGENTE"}
                      </div>
                    )}
                  </div>

                  <div className="result-right">
                    <div className="result-stats">
                      <div><span>Entrada</span><strong>{result.label}</strong></div>
                      <div><span>Leitura</span><strong>{result.reversed_reading ? "Dir → Esq" : "Esq → Dir"}</strong></div>
                      <div><span>Ângulo PCA</span><strong>{result.angle_deg}°</strong></div>
                      <div><span>Confiança</span><strong>{result.confidence}%</strong></div>
                      <div><span>Tempo</span><strong>{result.elapsed_ms} ms</strong></div>
                    </div>
                    <a
                      href="/api/export-diagnostic"
                      download="diagnostico_resistor.png"
                      className="btn-export"
                    >
                      💾 Baixar Figura 2×3 (PNG)
                    </a>
                  </div>
                </section>

                <section className="grid-6">
                  <div className="stage-card">
                    <h3>1. Imagem de Entrada</h3>
                    <img src={result.images.original} alt="Imagem original" />
                  </div>

                  <div className="stage-card">
                    <h3>2. Balanço de Branco (Gray World)</h3>
                    <img src={result.images.preprocessed} alt="Imagem pré-processada" />
                  </div>

                  <div className="stage-card">
                    <h3>3. Segmentação (Otsu + Morfologia) • PCA {result.angle_deg}°</h3>
                    <img src={result.images.segmentation} alt="Segmentação do corpo" />
                  </div>

                  <div className="stage-card">
                    <h3>4. Corpo Alinhado + Filtro Bilateral e Faixas</h3>
                    <img src={result.images.aligned} alt="Corpo alinhado com faixas" className="aligned-img" />
                  </div>

                  <div className="stage-card">
                    <h3>5. Perfil Longitudinal ΔE(x) em CIE L*a*b*</h3>
                    <ProfileChart profile={result.profile} />
                  </div>

                  <div className="stage-card">
                    <h3>6. Faixas Classificadas (IEC 60062)</h3>
                    <div className="bands-row">
                      {result.profile.bands.map((b) => (
                        <div className="band-chip" key={b.index}>
                          <div className="swatch-lg" style={{ backgroundColor: b.hex_color }} />
                          <div className="band-idx">F{b.index}</div>
                          <div className="band-name">{b.color_pt}</div>
                        </div>
                      ))}
                    </div>
                    {result.error_message && <p className="warn-msg">{result.error_message}</p>}
                  </div>
                </section>
              </>
            )}
          </main>
        </div>
      )}
    </div>
  );
}

function ColorField({ label, value, onChange, options, colorMap }) {
  const hex = colorMap[value]?.hex_color || "#888";
  return (
    <div className="color-field">
      <label>{label}</label>
      <div className="color-select-wrap">
        <span className="swatch-sm" style={{ backgroundColor: hex }} />
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          {options.map((c) => (
            <option key={c.key} value={c.key}>
              {c.pt_name}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
