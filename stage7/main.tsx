/// <reference types="vite/client" />
import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "motion/react";
import {
  LayoutDashboard,
  UserRound,
  Route,
  Network,
  FlaskConical,
  ChartNoAxesCombined,
  Database,
  ChevronDown,
  ChevronRight,
  ArrowRight,
  ArrowUpRight,
  RotateCcw,
  BookOpen,
  Target,
  Layers,
  CheckCheck,
  Flag,
  PanelLeft,
  Monitor,
  Compass,
  RefreshCw,
  Expand,
  Shrink,
} from "lucide-react";
import { api, Chart, plot, pct, id } from "./shared";
import Landscape from "./Landscape";
import { Recommend, Graph, Lab, Analysis } from "./views";
import "./style.css";
const nav = [
  "学习概览",
  "学生画像",
  "路径推荐",
  "知识图谱",
  "模拟学习",
  "数据分析",
];
const icons = [
  LayoutDashboard,
  UserRound,
  Route,
  Network,
  FlaskConical,
  ChartNoAxesCombined,
];
const defaults = {
  ds: "assist09",
  student: 32,
  length: 5,
  seed: 2026,
  extra: [] as number[][],
  target: 98,
};
function App() {
  const [page, setPage] = state(0),
    [q, Q] = state(defaults),
    [data, D] = state<any>(),
    [profile, P] = state<any>(),
    [result, R] = state<any>(),
    [err, E] = state(""),
    [busy, B] = state(false),
    [mini, M] = state(false),
    [full, F] = state(false);
  const ticket = useRef(0);
  function go(n: number) {
    setPage(n);
    window.scrollTo(0, 0);
    E("");
  }
  function change(p: any) {
    ticket.current++;
    B(false);
    R(null);
    Q({ ...q, ...p });
    E("");
  }
  function student(i: number) {
    change({ student: i, target: data.students[i - 1].target, extra: [] });
  }
  function dataset(ds: string) {
    if (ds !== q.ds) D(null);
    change({
      ...defaults,
      ds,
      student: ds == "junyi" ? 4 : 32,
      target: ds == "junyi" ? 749 : 98,
    });
    go(0);
  }
  function reset() {
    dataset("assist09");
    M(false);
  }
  useEffect(() => {
    let f = () => F(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", f);
    return () => document.removeEventListener("fullscreenchange", f);
  }, []);
  useEffect(() => {
    let ok = true;
    api("data/" + q.ds)
      .then((d) => {
        if (ok) D(d);
      })
      .catch((e) => E(e.message));
    return () => {
      ok = false;
    };
  }, [q.ds]);
  useEffect(() => {
    let ok = true;
    P(null);
    api("run", { ...q, mode: "profile" })
      .then((p) => {
        if (ok) P(p);
      })
      .catch((e) => {
        if (ok) E(e.message);
      });
    return () => {
      ok = false;
    };
  }, [q.ds, q.student, q.target, q.extra]);
  async function generate(mode = "live", patch: any = {}, dest = 2) {
    const next = { ...q, ...patch },
      t = ++ticket.current;
    Q(next);
    go(dest);
    B(true);
    R(null);
    try {
      const r = await api("run", { ...next, mode });
      if (t === ticket.current) R({ ...r, mode });
    } catch (e: any) {
      if (t === ticket.current) E(e.message);
    } finally {
      if (t === ticket.current) B(false);
    }
  }
  const C = {
    data,
    profile,
    q,
    change,
    student,
    generate,
    result,
    busy,
    go,
    E,
  };
  const Icon = icons[page];
  return (
    <div className={"shell " + (mini ? "mini" : "")}>
      <aside>
        <button className="brand" onClick={() => go(0)}>
          <img src="/mark.svg" />
          <b>知径</b>
        </button>
        <div className="caption">学习空间</div>
        {nav.map((n, i) => {
          const I = icons[i];
          return (
            <React.Fragment key={i}>
              {i === 4 && <div className="caption split">实验与分析</div>}
              <button
                title={n}
                onClick={() => go(i)}
                className={"nav " + (page === i ? "active" : "")}
              >
                <I size={19} />
                <span>{n}</span>
              </button>
            </React.Fragment>
          );
        })}
        <div className="foot">
          <button className="nav" onClick={reset} title="重置演示">
            <RotateCcw size={18} />
            <span>重置演示</span>
          </button>
          <div className="status">
            <i /> <span>本地服务{data ? "已连接" : "连接中"}</span>
          </div>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <button
            className="bare collapse"
            title="收起或展开导航"
            onClick={() => M(!mini)}
          >
            <PanelLeft size={19} />
          </button>
          <span className="crumb">
            学习路径推荐系统 <ChevronRight size={14} />
            <b>{nav[page]}</b>
          </span>
          <div className="right">
            <label className="select">
              <Database size={16} />
              <select
                aria-label="数据集"
                value={q.ds}
                onChange={(e) => dataset(e.target.value)}
              >
                <option value="assist09">ASSIST09</option>
                <option value="junyi">Junyi</option>
              </select>
              <ChevronDown size={14} />
            </label>
            <label className="select student">
              <span className="avatar">
                <UserRound size={17} />
              </span>
              <select
                aria-label="学生"
                value={q.student}
                disabled={!data}
                onChange={(e) => student(+e.target.value)}
              >
                {Array.from({ length: 100 }, (_, i) => (
                  <option key={i} value={i + 1}>
                    学生 {id(i + 1)}
                  </option>
                ))}
              </select>
              <ChevronDown size={14} />
            </label>
            <button
              className="bare fullscreen"
              title="全屏演示"
              onClick={() =>
                full
                  ? document.exitFullscreen()
                  : document.documentElement.requestFullscreen()
              }
            >
              {full ? <Shrink size={18} /> : <Expand size={18} />}
            </button>
          </div>
        </header>
        <main>
          {err && (
            <div className="warn">
              {err} <button onClick={() => location.reload()}>重新载入</button>
            </div>
          )}
          {data && profile ? (
            <motion.div
              key={page}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.22 }}
            >
              <div className="heading">
                <h1>{nav[page]}</h1>
                {page < 2 ? (
                  <span className="muted">
                    学生 {id(q.student)}　·　
                    {q.ds === "junyi" ? "Junyi 2015" : "ASSISTments 2009"}
                  </span>
                ) : (
                  <span className="muted">
                    <Icon size={16} />{" "}
                    {
                      [
                        "",
                        "",
                        "KnowLP 推荐模型",
                        "先修与相似关系",
                        "DKT 知识追踪",
                        "公开数据适配实验",
                      ][page]
                    }
                  </span>
                )}
              </div>
              {page <= 1 ? (
                <Overview {...C} detail={page === 1} />
              ) : page === 2 ? (
                <Recommend {...C} />
              ) : page === 3 ? (
                <Graph {...C} />
              ) : page === 4 ? (
                <Lab {...C} />
              ) : (
                <Analysis {...C} />
              )}
            </motion.div>
          ) : (
            !err && (
              <div className="loading">
                <RefreshCw className="spin" /> 正在读取学习记录与模型权重…
              </div>
            )
          )}
        </main>
      </div>
    </div>
  );
}
function Overview({ data, profile, q, go, generate, change, detail }: any) {
  const s = data.students[q.student - 1],
    h: number[][] = s.history,
    all = h.concat(q.extra),
    correct = h.filter((a) => a[1]).length,
    unique = [...new Set(h.map((a) => a[0]))],
    names = data.names;
  const [chart, T] = state("目标预测"),
    [more, show] = state(false);
  const accuracy = h.map(
    (_, i) =>
      h.slice(Math.max(0, i - 4), i + 1).reduce((v, a) => v + a[1], 0) /
      Math.min(5, i + 1),
  );
  const values = chart === "目标预测" ? profile.curve : accuracy;
  const ordered = [...unique].sort((a, b) => profile.pred[a] - profile.pred[b]);
  const metrics: any[] = [
    [BookOpen, "历史作答", h.length, "次"],
    [CheckCheck, "作答正确率", pct(correct / h.length), ""],
    [Layers, "涉及知识点", unique.length, "个"],
    [Target, "目标预测正确率", pct(profile.pred[q.target]), ""],
  ];
  return (
    <>
      {!detail && (
        <section className="hero">
          <Landscape />
          <div className="heroText">
            <div className="eyebrow">
              <Flag size={15} fill="currentColor" />
              当前学习目标
            </div>
            <h2>{names[q.target]}</h2>
            <p>
              {q.extra.length
                ? "已加入 " +
                  q.extra.length +
                  " 次课堂反馈，原始学习记录保持不变。"
                : q.target === s.target
                  ? "根据最近一次错题，为你规划下一段学习路径。"
                  : "已选择学习目标，可根据当前知识状态生成路径。"}
            </p>
            <button className="primary" onClick={() => generate()}>
              生成学习路径 <ArrowRight size={17} />
            </button>
          </div>
        </section>
      )}
      <div className="metrics">
        {metrics.map(([I, t, v, u], i) => (
          <section key={i}>
            <div className={"badge b" + i}>
              <I size={22} />
            </div>
            <div>
              <small>{t}</small>
              <strong>
                {v}
                <em>{u}</em>
              </strong>
            </div>
          </section>
        ))}
      </div>
      <div className="columns">
        <section>
          <div className="row">
            <h3>学习表现趋势</h3>
            <div className="tabs">
              {["目标预测", "近期正确率"].map((t) => (
                <button
                  key={t}
                  className={chart === t ? "sel" : ""}
                  onClick={() => T(t)}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>
          <div className="hint">
            <i />
            {chart === "目标预测"
              ? names[q.target] + " · DKT 预测正确率"
              : "最近 5 次作答的滚动正确率"}
            <span>按作答顺序</span>
          </div>
          <Chart
            option={plot(
              values,
              values.map((_: any, i: number) => "" + (i + 1)),
              chart,
            )}
            height={222}
          />
        </section>
        <section>
          <div className="row">
            <h3>知识点掌握情况</h3>
            {!detail && (
              <button className="link" onClick={() => go(1)}>
                查看画像 <ChevronRight size={15} />
              </button>
            )}
          </div>
          <div className="hint">已练习知识点 · 按预测正确率升序</div>
          <div className="bars">
            {ordered.slice(0, detail ? undefined : 5).map((k) => {
              let v = profile.pred[k];
              return (
                <button
                  title="设为推荐目标"
                  key={k}
                  onClick={() => {
                    change({ target: k });
                    go(2);
                  }}
                >
                  <span>{names[k]}</span>
                  <b>{pct(v)}</b>
                  <div>
                    <div
                      style={{
                        width: pct(v),
                        background:
                          v < 0.5
                            ? "#efa558"
                            : v < 0.75
                              ? "#7199d8"
                              : "#20aa92",
                      }}
                    />
                  </div>
                </button>
              );
            })}
          </div>
        </section>
      </div>
      <section>
        <div className="row">
          <h3>{detail ? "历史作答记录" : "最近作答"}</h3>
          <button
            className="link"
            onClick={() => (detail ? show(!more) : go(1))}
          >
            {detail ? (more ? "收起" : "展开全部") : "全部记录"}{" "}
            <ArrowUpRight size={15} />
          </button>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "作答序号",
                  "知识点",
                  "练习题号",
                  "实际作答",
                  "作答后目标预测",
                  "操作",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {h
                .map(([k, y], i) => (
                  <tr key={i}>
                    <td>{id(i + 1)}</td>
                    <td>{names[k]}</td>
                    <td>#{s.items[i]}</td>
                    <td>
                      <span className={y ? "yes" : "no"}>
                        {y ? "答对" : "答错"}
                      </span>
                    </td>
                    <td>{pct(profile.curve[i])}</td>
                    <td>
                      <button
                        className="link"
                        onClick={() => {
                          change({ target: k });
                          go(2);
                        }}
                      >
                        设为目标
                      </button>
                    </td>
                  </tr>
                ))
                .reverse()
                .slice(0, detail ? (more ? 100 : 10) : 5)}
            </tbody>
          </table>
        </div>
        <p className="fine">
          统计范围为该生测试段最早的 {h.length}{" "}
          条合格作答。预测会随课堂反馈更新，历史统计仅计入原始记录。
        </p>
      </section>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
