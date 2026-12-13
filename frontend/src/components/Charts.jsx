import React, { useEffect, useRef } from 'react';
import Chart from 'chart.js/auto';

Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(148, 163, 184, 0.12)';

export function LiveLineChart({ labels, datasets, minY = undefined, maxY = undefined, height = 240 }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;
    chartRef.current = new Chart(canvasRef.current, {
      type: 'line',
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 200 },
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { labels: { color: '#cbd5e1', boxWidth: 12 } },
        },
        scales: {
          y: {
            ...(minY !== undefined ? { min: minY } : {}),
            ...(maxY !== undefined ? { max: maxY } : {}),
          },
        },
      },
    });
    return () => {
      chartRef.current?.destroy();
      chartRef.current = null;
    };
  }, []);

  useEffect(() => {
    const ch = chartRef.current;
    if (!ch) return;
    ch.data.labels = labels;
    datasets.forEach((ds, i) => {
      if (ch.data.datasets[i]) {
        ch.data.datasets[i].data = ds.data;
        ch.data.datasets[i].label = ds.label;
      } else {
        ch.data.datasets[i] = ds;
      }
    });
    ch.update('none');
  }, [labels, datasets]);

  return (
    <div style={{ height }} className="w-full relative">
      <canvas ref={canvasRef} />
    </div>
  );
}

export function ComparisonBarChart({ labels, datasets, horizontal = false, height = 240 }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;
    chartRef.current = new Chart(canvasRef.current, {
      type: 'bar',
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: horizontal ? 'y' : 'x',
        animation: { duration: 250 },
        plugins: {
          legend: { labels: { color: '#cbd5e1', boxWidth: 12 } },
        },
      },
    });
    return () => {
      chartRef.current?.destroy();
      chartRef.current = null;
    };
  }, [horizontal]);

  useEffect(() => {
    const ch = chartRef.current;
    if (!ch) return;
    ch.data.labels = labels;
    ch.data.datasets = datasets;
    ch.update('none');
  }, [labels, datasets]);

  return (
    <div style={{ height }} className="w-full relative">
      <canvas ref={canvasRef} />
    </div>
  );
}
