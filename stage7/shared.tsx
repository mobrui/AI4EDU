import React, { useRef, useEffect, useState } from "react";
import * as echarts from "echarts";
import { Search, ChevronDown } from "lucide-react";
export const pct = (x: number) => (x * 100).toFixed(1) + "%",
  id = (i: number) => String(i).padStart(3, "0");
export async function api(url: string, q?: any) {
  const r = await fetch(
    "/api/" + url,
    q
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(q),
        }
      : {},
  );
  if (!r.ok) {
    let e = await r.json().catch(() => null);
    throw Error(
      typeof e?.detail == "string"
        ? e.detail
        : "请求未完成，请检查本地服务与输入参数",
    );
  }
  return r.json();
}
export function Chart({ option, height = 240, onClick }: any) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const c = echarts.init(ref.current!, null, { renderer: "svg" }),
      o = new ResizeObserver(() => c.resize());
    o.observe(ref.current!);
    c.setOption({
      textStyle: { fontFamily: "Microsoft YaHei, sans-serif" },
      animationDuration: 400,
      ...option,
    });
    if (onClick) c.on("click", onClick);
    return () => {
      o.disconnect();
      c.dispose();
    };
  }, [JSON.stringify(option)]);
  return <div ref={ref} style={{ height, width: "100%" }} />;
}
export function plot(
  values: number[],
  labels: string[],
  name: string,
  bar = false,
  percent = true,
  color = "#0c9680",
): any {
  return {
    grid: { top: 18, left: 6, right: 18, bottom: 10, containLabel: true },
    tooltip: {
      trigger: "axis",
      valueFormatter: (x: number) => (percent ? pct(x) : x.toLocaleString()),
    },
    xAxis: {
      type: "category",
      data: labels,
      boundaryGap: bar,
      axisLabel: { color: "#81909c", hideOverlap: true, margin: 13 },
      axisLine: { show: false },
      axisTick: { show: false },
    },
    yAxis: {
      type: "value",
      ...(percent ? { min: 0, max: 1, interval: 0.25 } : {}),
      axisLabel: {
        color: "#81909c",
        formatter: (x: number) =>
          percent ? Math.round(x * 100) + "%" : x.toLocaleString(),
      },
      splitLine: { lineStyle: { type: "dashed", color: "#e4ebef" } },
    },
    series: [
      {
        name,
        type: bar ? "bar" : "line",
        smooth: 0.23,
        data: values,
        symbol: "circle",
        symbolSize: values.length > 12 ? 6 : 8,
        barMaxWidth: 36,
        lineStyle: { width: 2.8, color },
        itemStyle: bar
          ? { color, borderRadius: [5, 5, 0, 0] }
          : { color: "white", borderWidth: 2, borderColor: color },
        areaStyle: bar
          ? undefined
          : {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: color + "52" },
                { offset: 1, color: color + "03" },
              ]),
            },
      },
    ],
  };
}
export function Picker({ names, value, onChange }: any) {
  const [search, set] = useState(""),
    [open, toggle] = useState(false);
  const rows = Object.keys(names).filter((k) =>
    (k + " " + names[k]).toLowerCase().includes(search.trim().toLowerCase()),
  );
  return (
    <div
      className="picker"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) toggle(false);
      }}
    >
      <button
        className="input"
        onClick={() => {
          toggle(!open);
          set("");
        }}
      >
        <span>{names[value]}</span>
        <ChevronDown size={15} />
      </button>
      {open && (
        <div className="menu">
          <label>
            <Search size={16} />
            <input
              autoFocus
              placeholder="搜索知识点或编号"
              value={search}
              onKeyDown={(e) => {
                if (e.key == "Escape") toggle(false);
                if (e.key == "Enter" && rows.length) {
                  onChange(+rows[0]);
                  toggle(false);
                }
              }}
              onChange={(e) => set(e.target.value)}
            />
          </label>
          {rows.map((k) => (
            <button
              key={k}
              onClick={() => {
                onChange(+k);
                toggle(false);
              }}
            >
              {names[k]} <small>#{k}</small>
            </button>
          ))}
          {!rows.length && <p>没有匹配的知识点</p>}
        </div>
      )}
    </div>
  );
}
export function Steps({ result, names, selected, choose }: any) {
  return (
    <div className="steps">
      {result.steps.map((s: any, i: number) => (
        <button
          key={i}
          className={selected === i ? "chosen" : ""}
          onClick={() => choose(i)}
        >
          <b>{String(i + 1).padStart(2, "0")}</b>
          <strong>{names[s.action]}</strong>
          <small>题号 {s.qid}</small>
        </button>
      ))}
    </div>
  );
}
