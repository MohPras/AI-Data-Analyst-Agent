"use client";

import dynamic from "next/dynamic";

const Plot = dynamic(() => import("react-plotly.js"), { ssr: false });

export function SalesChart() { return <Plot className="h-full w-full" useResizeHandler style={{ width: "100%", height: "100%" }} data={[{ x: ["Jul", "Agu", "Sep", "Okt", "Nov", "Des"], y: [120, 160, 145, 210, 240, 280], type: "scatter", mode: "lines+markers", line: { color: "#2563EB", width: 3 }, marker: { color: "#8B5CF6" }, name: "Pendapatan" }]} layout={{ autosize: true, margin: { l: 45, r: 20, t: 15, b: 35 }, paper_bgcolor: "transparent", plot_bgcolor: "transparent", font: { color: "#64748B", size: 11 }, yaxis: { title: "Rp juta", gridcolor: "#E2E8F0" }, xaxis: { gridcolor: "transparent" }, showlegend: false }} config={{ displayModeBar: false, responsive: true }} />; }
