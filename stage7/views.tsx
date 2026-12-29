import atlas from "./atlas.json";
import React, { useState, useEffect } from "react";
import {
  ArrowRight,
  Play,
  Pause,
  RotateCcw,
  Sparkles,
  Route,
  Network,
  BookOpen,
  Check,
  X,
  Download,
  RefreshCw,
  Users,
  Flag,
} from "lucide-react";
import { api, pct, id, Chart, plot, Picker, Steps } from "./shared";
function Metrics({ r }: any) {
  return (
    <div className="summary">
      {[
        ["起始预测", pct(r.initial)],
        ["结束预测", pct(r.final)],
        ["归一化增益", r.gain.toFixed(4)],
        ["推理耗时", Math.round(r.ms) + " ms"],
      ].map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <b>{v}</b>
        </div>
      ))}
    </div>
  );
}
export function Recommend({
  q,
  change,
  data,
  generate,
  result: r,
  busy,
  go,
  E,
}: any) {
  let names = data.names,
    s = data.students[q.student - 1];
  const [sel, S] = useState(0),
    [note, N] = useState<any>(),
    [loading, L] = useState(false);
  useEffect(() => {
    S(0);
    N(null);
    L(false);
  }, [r]);
  const a = r?.steps[sel] || r?.steps[0];
  const ref = React.useRef(r);
  ref.current = r;
  async function explain(refresh = false) {
    L(true);
    E("");
    try {
      let n = await api(refresh ? "note?refresh=true" : "note", {
        ...q,
        mode: r.mode,
      });
      if (ref.current === r) N(n);
    } catch (e: any) {
      if (ref.current === r) E(e.message);
    } finally {
      if (ref.current === r) L(false);
    }
  }
  return (
    <>
      <section className="filters">
        <div>
          <small>目标知识点</small>
          <Picker
            names={names}
            value={q.target}
            onChange={(target: number) => change({ target })}
          />
        </div>
        <div>
          <small>路径长度</small>
          <div className="tabs">
            {[5, 10].map((n) => (
              <button
                key={n}
                className={n === q.length ? "sel" : ""}
                onClick={() => change({ length: n })}
              >
                {n} 步
              </button>
            ))}
          </div>
        </div>
        <div>
          <small>随机种子</small>
          <input
            className="input"
            type="number"
            min="0"
            max="2147483647"
            value={q.seed}
            onChange={(e) =>
              change({
                seed: Math.max(
                  0,
                  Math.min(2147483647, Math.trunc(+e.target.value)),
                ),
              })
            }
          />
        </div>
        <button className="primary" disabled={busy} onClick={() => generate()}>
          <Route size={17} />
          {busy ? "生成中…" : "生成路径"}
        </button>
      </section>
      <div className="row subrow">
        <span>
          {q.extra.length
            ? "已追加 " + q.extra.length + " 次人工反馈"
            : "当前学生 · " + id(q.student)}
          　 /　 末步固定为目标技能
        </span>
        <button
          className="link"
          disabled={busy}
          onClick={() =>
            generate("archive", {
              target: s.target,
              extra: [],
              seed: [2026, 2027, 2028].includes(q.seed) ? q.seed : 2026,
            })
          }
        >
          <RotateCcw size={15} /> 恢复原始目标并回放实验
        </button>
      </div>
      <div className="demos">
        <span>课堂案例</span>
        {(q.ds === "assist09" ? [5, 18, 68] : [4, 50]).map((i: number) => (
          <button
            disabled={busy}
            key={i}
            onClick={() =>
              generate("archive", {
                student: i,
                target: data.students[i - 1].target,
                extra: [],
                length: 5,
                seed: 2026,
              })
            }
          >
            学生 {id(i)}
          </button>
        ))}
        <small>
          {q.ds === "assist09" ? "两步以内方程" : "认识钟表"} · 5 步回放
        </small>
      </div>
      {!r ? (
        <section className="empty">
          <Route size={36} />
          <h3>{busy ? "正在运行 KnowLP…" : "选择目标，生成学习路径"}</h3>
          <p>模型将根据作答历史和知识关系选择技能，再匹配练习题号。</p>
        </section>
      ) : (
        <>
          <section>
            <div className="row">
              <h3>
                {r.path.length} 步学习路径　<small>学生 {id(q.student)}</small>
              </h3>
              <span className="tag">
                {r.mode === "archive" ? "第六步实验回放" : "本机实时推理"}
              </span>
            </div>
            <Metrics r={r} />
            <Steps result={r} selected={sel} names={names} choose={S} />
            <div className="detail">
              <h4>
                第 {sel + 1} 步　{names[a.action]}　
                <small>技能 #{a.action}</small>
              </h4>
              <p>
                题号 #{a.qid}　 ·　 训练记录 {a.item_n} 次　 ·　 历史错误率{" "}
                {pct(a.item_error)}
              </p>
              <p>
                当前技能预测 {pct(a.kt_before)} → {pct(a.kt_after)}　 ·　 模拟
                {a.answer ? "答对" : "答错"}后，目标预测为 {pct(a.target_after)}
              </p>
              <p>
                {a.forced
                  ? "最后一步由程序指定为目标技能。"
                  : data.pre.some(
                        ([u, v]: any) => u === a.action && v === q.target,
                      )
                    ? "该技能是目标的直接先修知识。"
                    : a.action === q.target
                      ? "本步直接练习目标技能。"
                      : "该技能由策略从候选技能中选出。"}
              </p>
            </div>
            <div className="actions">
              <button className="primary" onClick={() => go(4)}>
                <Play size={16} />
                模拟学习
              </button>
              <button className="outline" onClick={() => go(3)}>
                <Network size={16} />
                查看图谱
              </button>
              <button
                className="outline"
                disabled={loading}
                onClick={() => explain()}
              >
                <Sparkles size={16} />
                {loading ? "解读中…" : "DeepSeek 解读"}
              </button>
            </div>
            {note && (
              <div className="detail">
                <div className="row">
                  <h4>{note.source}</h4>
                  <button
                    className="link"
                    disabled={loading}
                    onClick={() => explain(true)}
                  >
                    <RefreshCw size={14} />
                    {note.missing ? "在线生成解读" : "在线重新解读"}（消耗额度）
                  </button>
                </div>
                <p>{note.text}</p>
              </div>
            )}
            <p className="fine">
              模拟预测不代表真实提分。默认只查看缓存，点击在线按钮才会发送知识点名称、顺序与预测摘要。批量实验与单人推理的随机数顺序可能不同。
            </p>
          </section>
        </>
      )}
    </>
  );
}
export function Graph({ data, q, profile, result: r, go, change }: any) {
  const [center, C] = useState(q.target),
    [type, T] = useState("全部关系"),
    [zoom, Z] = useState(0);
  useEffect(() => {
    C(q.target);
    Z(0);
  }, [q.target, data, q.student]);
  const names = data.names,
    route: number[] = r?.path || [];
  const book = (atlas as any)[q.ds];
  const mode = ["全部关系","先修关系","相似关系"].indexOf(type);
  const views = book.views[mode];
  const example = q.ds==="assist09" ? [98,98,8][mode] : book.examples[mode][0];
  const focus = views[center] ? center : example;
  const {points,edges} = views[focus];
  const nodes:number[] = points.map((pt:any)=>pt[0]);
  const demo = edges.some((e:any)=>e[2]===1);
  const links = (edges as number[][])
    .map(([a, b, t]) => ({
      source: "" + a,
      target: "" + b,
      symbol: ["none", t===2 ? "none" : "arrow"],
      symbolSize: 8,
      lineStyle: {
        color: t===2 ? "#5864bf" : t===1 ? "#b26d20" : "#178571",
        type: t===2 ? "dashed" : "solid",
        curveness: 0.035,
        width: 2.3,
        opacity: 0.8,
      },
    }));
  const color = (k: number) =>
    k === q.target ? "#234f7e" : profile.pred[k] < 0.5 ? "#dd9044" : "#168d80";
  const option = {
    tooltip: {
      formatter: (p: any) =>
        p.dataType === "node"
          ? names[+p.data.id] + " · " + pct(profile.pred[+p.data.id])
          : p.data.lineStyle.type === "dashed"
            ? "相似关系"
            : "先修关系",
      renderMode: "richText",
    },
    series: [
      {
        type: "graph",
        roam: true,
        layout: "none",
        zoom: 1,
        scaleLimit: { min: 0.45, max: 3 },
        left: "14%",
        right: "14%",
        top: "12%",
        bottom: "15%",
        emphasis: { focus: "adjacency" },
        data: nodes.map((k, i) => {

          return {
            id: "" + k,
            name: names[k],
            x: points[i][1], y: points[i][2],
            symbolSize: i ? 34 : 56,
            itemStyle: {
              color: color(k),
              borderColor: route.includes(k) ? "#ffc35b" : "#e3f3ec",
              borderWidth: route.includes(k) ? 5 : 2,
            },
            label: {
              show: true,
              position: "bottom",
              fontSize: 12,
              color: "#17364a",
              width: 110,
              overflow: "truncate",
              backgroundColor: "#ffffffeb",
              padding: 3,
            },
          };
        }),
        links,
      },
    ],
  };
  return (
    <>
      <section className="graph">
        <div className="row">
          <Picker names={names} value={center} onChange={C} />
          <div className="tabs">
            {["全部关系", "先修关系", "相似关系"].map((t) => (
              <button
                className={type === t ? "sel" : ""}
                key={t}
                onClick={() => T(t)}
              >
                {t}
              </button>
            ))}
          </div>
          <button
            className="link"
            onClick={() => {
              Z(zoom + 1);
              C(q.target);
              T("全部关系");
            }}
          >
            复位
          </button>
        </div>
        <div className="hint">
          实线箭头从先修指向后继，紫色虚线表示相似。大圆为中心，蓝色为学习目标，橙色为预测低于 50%，金边为已推荐。
          {demo && <b style={{color:"#995213"}}> 棕色箭头为平均数教学示例，不参与模型推荐。</b>}
        </div>
        {focus!==center && <div className="hint" style={{color:"#895010"}}>
          {names[center]}暂无{mode==="全部关系"?"关联":type}记录，以下展示「{names[focus]}」的{type}案例。
          <button className="link" onClick={()=>C(focus)}>查看该案例</button>
        </div>}
          <Chart
            key={zoom+"-"+focus+"-"+mode}
            option={option}
            height={435}
            onClick={(p: any) => {
              if (p.dataType === "node") C(+p.data.id);
            }}
          />
        <div className="row">
          <p>{names[focus]} · {nodes.length} 个知识点，{links.length} 条关系。点击节点展开，滚轮缩放。</p>
          <button
            className="primary"
            onClick={() => {
              change({ target: focus });
              go(2);
            }}
          >
            {names[focus]}设为目标 <ArrowRight size={16} />
          </button>
        </div>
      </section>
      <section>
        <h3>
          {names[center]}　{pct(profile.pred[center])}
        </h3>
        {["直接先修", "后继知识", "相似知识"].map((n, i) => (
          <div key={n} className="rel">
            <b>{n}</b>
            {[
              ...new Set<number>(
                (i === 2 ? book.sim : book.pre)
                  .filter(([a, b]: any) =>
                    i === 2
                      ? a === center || b === center
                      : i === 0
                        ? b === center
                        : a === center,
                  )
                  .map(([a, b]: any) => (a === center ? b : a)),
              ),
            ].map((k) => (
              <button key={k} className="tag" onClick={() => C(k)}>
                {names[k]}{i!==2 && q.ds==="assist09" && (center===8 || k===8) ? "（教学示例）" : ""}
              </button>
            ))}
            <span className="none">无记录</span>
          </div>
        ))}
        {r && <p>推荐顺序　{route.map((k) => names[k]).join(" → ")}</p>}
      </section>
    </>
  );
}
export function Lab({ result: r, q, data, generate, busy, E }: any) {
  const [auto, A] = useState(false),
    [i, I] = useState(0),
    [manual, M] = useState(false),
    [answers, U] = useState<number[][]>([]),
    [curve, V] = useState<number[]>([]),
    [other, O] = useState(q.student === 68 ? 18 : 68),
    [comp, K] = useState<any>(),
    [wait, W] = useState(false);
  const tok = React.useRef(0);
  function clear() {
    tok.current++;
    A(false);
    I(0);
    U([]);
    V([]);
    W(false);
    K(null);
  }
  useEffect(() => {
    clear();
    O(q.student === 68 ? 18 : 68);
  }, [r, q.student]);
  useEffect(() => {
    if (auto && r && i < r.path.length) {
      let t = setTimeout(() => I(i + 1), 1400);
      return () => clearTimeout(t);
    } else A(false);
  }, [auto, i, r]);
  if (!r)
    return (
      <section className="empty">
        <Route size={36} />
        <h3>从当前目标开始模拟</h3>
        <p>
          {data.names[q.target]}　·　{q.length} 步
        </p>
        <button
          className="primary"
          disabled={busy}
          onClick={() => generate("live", {}, 4)}
        >
          {busy ? "计算中…" : "生成模拟路径"}
        </button>
      </section>
    );
  const idx = manual ? answers.length : i,
    step = r.steps[idx],
    values = [
      r.initial,
      ...(manual ? curve : r.steps.slice(0, i).map((s: any) => s.target_after)),
    ];
  async function execute(fn: () => Promise<void>) {
    W(true);
    try {
      await fn();
    } catch (e: any) {
      E(e.message);
    } finally {
      W(false);
    }
  }
  function answer(y: number) {
    let u = [...answers, [step.action, y]],
      t = tok.current;
    execute(async () => {
      const p = await api("run", {
        ...q,
        mode: "profile",
        extra: q.extra.concat(u),
      });
      if (t === tok.current) {
        U(u);
        V(p.curve.slice(-u.length));
      }
    });
  }
  function compare() {
    let t = tok.current;
    execute(async () => {
      let results = await Promise.all(
        [q.student, other].map((student) =>
          api("run", { ...q, mode: "live", student, extra: [] }),
        ),
      );
      if (t === tok.current) K(results);
    });
  }
  return (
    <>
      <section>
        <div className="row">
          <h3>
            {data.names[q.target]}　{idx} / {r.path.length}
          </h3>
          <div className="tabs">
            {["自动模拟", "人工反馈"].map((n, j) => (
              <button
                key={n}
                className={+manual === j ? "sel" : ""}
                onClick={() => {
                  clear();
                  M(!!j);
                }}
              >
                {n}
              </button>
            ))}
          </div>
        </div>
        <p>
          {manual
            ? "按当前固定路径录入答题结果，DKT 即时更新。切换模式或离开页面会清空未应用的反馈。"
            : "按模型轨迹逐步播放，正误由初始预测是否超过 0.5 决定。"}
        </p>
        <Steps
          result={r}
          names={data.names}
          selected={Math.min(idx, r.path.length - 1)}
          choose={(n: number) => {
            A(false);
            if (!manual) I(n);
            else if (n < idx) {
              U(answers.slice(0, n));
              V(curve.slice(0, n));
              tok.current++;
            }
          }}
        />
        <div className="detail">
          <h4>
            {step
              ? "下一步 · " + data.names[step.action] + "　题号 #" + step.qid
              : "已完成全部步骤"}
            　 /　 目标预测 {pct(values.at(-1))}
          </h4>
          {idx > 0 && (
            <p>
              上一步练习 {data.names[r.path[idx - 1]]}　·　
              {manual ? "人工反馈" : "模拟反馈"}
              {(manual ? answers[idx - 1][1] : r.steps[idx - 1].answer)
                ? "答对"
                : "答错"}
            </p>
          )}
          {manual && q.extra.length + idx >= 50 && (
            <p>已达到 50 次反馈上限，请应用本轮反馈或重置演示。</p>
          )}
          <div className="actions">
            {manual ? (
              <>
                {step && (
                  <>
                    <button
                      disabled={wait || q.extra.length + idx >= 50}
                      className="primary"
                      onClick={() => answer(1)}
                    >
                      <Check size={16} />
                      答对
                    </button>
                    <button
                      disabled={wait || q.extra.length + idx >= 50}
                      className="outline"
                      onClick={() => answer(0)}
                    >
                      <X size={16} />
                      答错
                    </button>
                  </>
                )}
                <button
                  className="outline"
                  disabled={!idx || wait || q.extra.length + idx > 50}
                  onClick={() =>
                    generate("live", { extra: q.extra.concat(answers) })
                  }
                >
                  应用反馈并重新推荐
                </button>
              </>
            ) : (
              <>
                <button
                  className="outline"
                  disabled={!idx}
                  onClick={() => {
                    A(false);
                    I(i - 1);
                  }}
                >
                  上一步
                </button>
                <button
                  className="primary"
                  disabled={!step}
                  onClick={() => {
                    A(false);
                    I(i + 1);
                  }}
                >
                  下一步
                </button>
                <button
                  className="outline"
                  disabled={!step}
                  onClick={() => A(!auto)}
                >
                  {auto ? <Pause size={16} /> : <Play size={16} />}
                  {auto ? "暂停" : "自动播放"}
                </button>
              </>
            )}
            <button className="link" onClick={clear}>
              <RotateCcw size={15} />
              从头开始
            </button>
          </div>
        </div>
        <Chart
          option={plot(
            values,
            [
              "起点",
              ...r.path.map((_: any, j: number) => "第 " + (j + 1) + " 步"),
            ],
            "目标预测",
          )}
          height={220}
        />
        <p className="fine">
          题库提供题号和作答统计，不含完整题干。人工反馈仅用于本次课堂模拟，最多累计
          50 次。重新推荐会生成一条新的完整路径。
        </p>
      </section>
      <section>
        <div className="row">
          <h3>同目标学生对比</h3>
          <select
            className="input"
            value={other}
            disabled={wait}
            onChange={(e) => {
              O(+e.target.value);
              K(null);
            }}
          >
            {data.students.map(
              (_: any, j: number) =>
                j + 1 !== q.student && (
                  <option key={j} value={j + 1}>
                    学生 {id(j + 1)}
                  </option>
                ),
            )}
          </select>
          <button className="primary" disabled={wait} onClick={compare}>
            <Users size={16} />
            对比路径
          </button>
        </div>
        <p>
          两人均用原始作答历史、相同种子与当前目标实时推理，不加入课堂反馈。
        </p>
        {comp?.map((x: any, j: number) => (
          <div className="detail" key={j}>
            <h4>
              学生 {id(j ? other : q.student)}　·　
              {data.students[(j ? other : q.student) - 1].history.length}{" "}
              条历史　·　平均题目错误率{" "}
              {pct(
                x.steps.reduce((v: number, a: any) => v + a.item_error, 0) /
                  x.steps.length,
              )}
            </h4>
            <p>{x.path.map((k: number) => data.names[k]).join(" → ")}</p>
            <Metrics r={x} />
          </div>
        ))}
      </section>
    </>
  );
}
export function Analysis({ data, q }: any) {
  const [tab, T] = useState(0),
    [sel, S] = useState(0);
  const st = data.stats,
    raw = q.ds === "junyi" ? 25925992 : 346860,
    rows = data.summary;
  const flow = ["历史作答", "知识追踪", "知识关系", "策略推理", "学习反馈"];
  return (
    <>
      <div className="row subrow">
        <div className="tabs">
          {["数据集分析", "模型实验", "算法原理"].map((x, i) => (
            <button
              className={i === tab ? "sel" : ""}
              key={i}
              onClick={() => T(i)}
            >
              {x}
            </button>
          ))}
        </div>
        <a
          className="link"
          href={tab === 0 ? "/report/mine" : "/report/model"}
          target="_blank"
          rel="noreferrer"
        >
          <BookOpen size={16} />
          查看完整报告
        </a>
      </div>
      {tab === 0 ? (
        <>
          <section>
            <h3>数据清洗与样本规模</h3>
            <div className="summary">
              {[
                ["原始作答", raw],
                ["剔除记录", raw - st.events],
                ["清洗后作答", st.events],
                ["学生人数", st.students],
              ].map(([t, v]) => (
                <div key={t}>
                  <small>{t}</small>
                  <b>{v.toLocaleString()}</b>
                </div>
              ))}
            </div>
            <p>
              {q.ds === "junyi"
                ? "去除重复作答，保留原始练习顺序。"
                : "排除缺失技能的记录，保留多技能题的单次作答结构。"}
              每名学生的作答次数中位数为 {st.med} 次。
            </p>
          </section>
          <section>
            <h3>练习次数分布</h3>
            <p>横轴为每名学生的练习次数，纵轴为学生人数。</p>
            <Chart
              option={plot(
                data.activity.map((x: any) => x.students),
                [
                  "1",
                  "2–4",
                  "5–9",
                  "10–19",
                  "20–49",
                  "50–99",
                  "100–199",
                  "200–499",
                  "500+",
                ],
                "人数",
                true,
                false,
              )}
            />
            <div className="detail">
              <h4>班级表现应当怎样读？</h4>
              <p>
                按作答统计，正确率为 {pct(st.event_acc)}
                。先算每人的正确率再平均，结果为 {pct(st.student_acc)}
                。高频学习者对前者影响更大。教学分组前，建议单独核查低频学生的记录是否充足。
              </p>
            </div>
          </section>
        </>
      ) : tab === 1 ? (
        <section>
          <h3>模拟增益与路径长度</h3>
          <p>
            100 名学生，3 个推理种子，固定五步策略权重。论文表 2 仅作背景参照。
          </p>
          <Chart
            option={plot(
              rows.map((x: any) => x.mean),
              rows.map((x: any) => x.length + " 步"),
              "平均归一化增益",
              true,
              false,
            )}
          />
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "步长",
                    "Mean",
                    "标准差",
                    "论文参照",
                    "重复率",
                    "均值 ms",
                    "P95 ms",
                    "内存 MiB",
                  ].map((x) => (
                    <th key={x}>{x}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((x: any) => (
                  <tr key={x.length}>
                    {[
                      x.length,
                      x.mean.toFixed(4),
                      x.sd.toFixed(4),
                      x.paper.toFixed(4),
                      pct(x.repeat),
                      Math.round(x.ms),
                      Math.round(x.p95),
                      Math.round(x.rss),
                    ].map((v, i) => (
                      <td key={i}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            模拟增益 =（结束预测 − 起始预测）/（1 −
            起始预测）。两套数据的五步平均增益最高。长路径会反复练习相同技能，不能据此推断实际教学效果。
          </p>
        </section>
      ) : (
        <section>
          <h3>从学生记录到推荐路径</h3>
          <div className="steps">
            {flow.map((t, i) => (
              <button
                key={i}
                className={sel === i ? "chosen" : ""}
                onClick={() => S(i)}
              >
                <b>0{i + 1}</b>
                <strong>{t}</strong>
              </button>
            ))}
          </div>
          <div className="detail">
            <h4>{flow[sel]}</h4>
            <p>
              {
                [
                  "两套数据各选 100 名学生，保留测试段最早的 5 至 20 条合格单技能题记录，默认目标是最近答错的技能。",
                  "DKT 将知识点和作答正误编码，估计每个知识点的预测正确率。未练习过的技能估计更需谨慎。",
                  "知识图谱展示预先整理的扩展关系，推荐模型沿用初版图谱。在线解读只解释路径，不决定推荐。",
                  "沿用 KnowLP 适配版的先修、相似与难度策略，匹配实际题号，最后一步固定为目标。原仓库缺失的映射与权重由本地构建。",
                  "实验模式按起始预测生成模拟正误，人工模式由演示者输入。两种模式均通过 DKT 更新预测，人工模式可以应用反馈后再次推荐。",
                ][sel]
              }
            </p>
          </div>
        </section>
      )}
    </>
  );
}
