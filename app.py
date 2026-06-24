from datetime import datetime
import ast
import json
from math import ceil

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from data_scoring import DIMENSION_RULES, QUESTIONS, TYPE_CODES
from utils_scoring import build_type_code, calculate_scores, describe_top_types, get_careers, rank_dimensions
from utils_storage import CSV_PATH, save_response_row

st.set_page_config(page_title="职业人格测评系统", page_icon="◼", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at top, #18202b 0%, #0b0f14 52%, #05070a 100%);
        color: #e8eef6;
    }
    .block-container {
        padding-top: 1.75rem;
        padding-bottom: 2rem;
        max-width: 1240px;
    }
    .card {
        background: rgba(15, 20, 28, 0.82);
        border: 1px solid rgba(140, 160, 180, 0.18);
        border-radius: 18px;
        padding: 1.2rem 1.35rem;
        box-shadow: 0 16px 50px rgba(0, 0, 0, 0.35);
        margin-bottom: 1rem;
    }
    .hero {
        background: linear-gradient(135deg, rgba(77,124,255,0.18), rgba(124,77,255,0.08));
        border: 1px solid rgba(140, 160, 180, 0.2);
        border-radius: 22px;
        padding: 1.5rem 1.6rem;
        margin-bottom: 1rem;
    }
    .muted { color: #9fb0c3; }
    div[data-testid="stRadio"] label { color: #e8eef6 !important; }
    div[data-baseweb="tab-list"] { gap: 0.4rem; }
    div[data-baseweb="tab"] { background: rgba(15,20,28,0.7); border-radius: 12px 12px 0 0; }
    button[kind="primary"] { background: linear-gradient(135deg, #4d7cff, #7c4dff); border: none; }
    </style>
    """,
    unsafe_allow_html=True,
)

DIMENSION_ORDER = list(DIMENSION_RULES.keys())
CATEGORY_DESCRIPTIONS = {
    "常规型": "重视秩序、规则和细节，适合流程稳定、标准明确的工作。",
    "现实型": "偏好动手实践、技术操作与具体成果，适合实操性岗位。",
    "研究型": "关注分析、探索与逻辑推理，适合研究与技术分析工作。",
    "管理型": "善于组织、协调与决策，适合带团队和推动项目。",
    "社会型": "乐于沟通、帮助和服务他人，适合教育、咨询与服务类工作。",
    "艺术型": "重视创造、表达与审美，适合设计、创作与内容类工作。",
}


def init_state():
    st.session_state.setdefault("started", False)
    st.session_state.setdefault("answers", {})


init_state()


def score_to_json(scores):
    return json.dumps(scores, ensure_ascii=False)


def compute_result(answers):
    scores = calculate_scores(answers)
    ranked = rank_dimensions(scores)
    top_three, code = build_type_code(ranked)
    careers = get_careers(top_three, code)
    descriptions = describe_top_types(top_three)
    return scores, ranked, top_three, code, careers, descriptions


def question_groups():
    grouped = {name: [] for name in DIMENSION_ORDER}
    for q in QUESTIONS:
        qid = q["id"]
        for name in DIMENSION_ORDER:
            rule = DIMENSION_RULES[name]
            if qid in rule["yes"] or qid in rule["no"]:
                grouped[name].append(q)
                break
    return grouped


def render_header():
    st.markdown(
        """
        <div class="hero">
            <h1 style="margin:0;color:#f3f7fb;">职业人格测评系统</h1>
            <p style="margin:0.45rem 0 0;color:#9fb0c3;">60 题职业人格测评 · 自动评分 · CSV 持久化 · 用户数据分析</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_home():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("说明")
    st.write("完成 60 题后会自动计算六维得分、生成前三人格组合、输出职业建议，并将结果保存到本地 CSV。")
    st.write("如需查看历史数据或上传其他 CSV，可切换到“数据分析”页。")
    st.markdown("</div>", unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("题目数量", 60)
    c2.metric("人格维度", len(DIMENSION_ORDER))
    c3.metric("保存方式", "CSV")

    st.subheader("六大维度概览")
    cols = st.columns(3)
    for idx, name in enumerate(DIMENSION_ORDER):
        rule = DIMENSION_RULES[name]
        cols[idx % 3].markdown(
            f"""
            <div class="card" style="margin-bottom:0.85rem; padding:1rem 1.05rem;">
                <div style="font-weight:700;color:#f3f7fb;">{name}</div>
                <div style="color:#9fb0c3;font-size:0.92rem;line-height:1.5;margin-top:0.35rem;">{CATEGORY_DESCRIPTIONS[name]}</div>
                <div style="color:#9fb0c3;font-size:0.88rem;margin-top:0.35rem;">计分题：{len(rule['yes']) + len(rule['no'])} 道</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_result_dashboard(scores, ranked, top_three, code, careers, descriptions, answers):
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("结果总览")
    metric_cols = st.columns(3)
    for i, (name, value) in enumerate(ranked[:3]):
        metric_cols[i].metric(name, value)
    st.write(f"**组合类型：** `{code}`")
    st.write(f"**前三类型：** {' / '.join(top_three)}")
    st.markdown('</div>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["概览", "职业推荐", "答题明细"])
    with tab1:
        render_result_overview(scores, ranked, top_three, descriptions)
    with tab2:
        render_career_recommendation(careers, top_three, code)
    with tab3:
        render_answer_detail(answers)


def render_result_overview(scores, ranked, top_three, descriptions):
    left, right = st.columns([1.05, 0.95])

    with left:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("六维得分")
        radar_df = pd.DataFrame({"类型": [item[0] for item in ranked], "分数": [item[1] for item in ranked]})
        radar_fig = go.Figure()
        radar_fig.add_trace(
            go.Scatterpolar(
                r=radar_df["分数"].tolist() + [radar_df["分数"].iloc[0]],
                theta=radar_df["类型"].tolist() + [radar_df["类型"].iloc[0]],
                fill="toself",
                line=dict(color="#7c4dff", width=3),
                fillcolor="rgba(124,77,255,0.22)",
                name="得分",
            )
        )
        radar_fig.update_layout(
            template="plotly_dark",
            margin=dict(l=20, r=20, t=20, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            polar=dict(radialaxis=dict(visible=True, gridcolor="rgba(255,255,255,0.15)", range=[0, max(8, max(scores.values()) + 1)])),
        )
        st.plotly_chart(radar_fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("分析结论")
        for name, desc in zip(top_three, descriptions):
            st.markdown(
                f"""
                <div style="padding:0.8rem 0;border-bottom:1px solid rgba(140,160,180,0.12);">
                    <div style="font-size:1rem;font-weight:700;color:#f3f7fb;">{name}</div>
                    <div style="color:#9fb0c3;margin-top:0.2rem;line-height:1.55;">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader("排名结构")
        ranking_df = pd.DataFrame(ranked, columns=["类型", "分数"])
        ranking_df["占比"] = ranking_df["分数"] / max(1, ranking_df["分数"].sum())
        st.dataframe(ranking_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("得分对比")
    bar_df = pd.DataFrame(ranked, columns=["类型", "分数"])
    fig = px.bar(
        bar_df,
        x="类型",
        y="分数",
        color="类型",
        text="分数",
        template="plotly_dark",
        color_discrete_sequence=["#7c4dff", "#4d7cff", "#43c6ac", "#f5a524", "#f25f5c", "#9c89ff"],
    )
    fig.update_layout(margin=dict(l=20, r=20, t=20, b=20), yaxis_title="分数", xaxis_title="")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)


def render_career_recommendation(careers, top_three, code):
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("职业推荐")
    st.caption(f"组合类型 `{code}` 对应的职业建议")
    cols = st.columns(2)
    for idx, career in enumerate(careers[:12]):
        cols[idx % 2].write(f"• {career}")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("类型关键词")
    keyword_map = {
        "常规型": "秩序、规范、细节、执行",
        "现实型": "动手、实操、技术、成果",
        "研究型": "分析、探索、推理、研究",
        "管理型": "组织、协调、决策、推进",
        "社会型": "沟通、帮助、服务、教育",
        "艺术型": "创意、表达、审美、自由",
    }
    for name in top_three:
        st.markdown(
            f"""
            <div style="padding:0.75rem 0;border-bottom:1px solid rgba(140,160,180,0.12);">
                <div style="font-weight:700;color:#f3f7fb;">{name}</div>
                <div style="color:#9fb0c3;">{keyword_map.get(name, '')}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)


def render_answer_detail(answers):
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("答案明细")
    preview = pd.DataFrame([{"题号": i, "答案": answers[i]} for i in range(1, len(QUESTIONS) + 1)])
    st.dataframe(preview, use_container_width=True, hide_index=True)
    st.markdown('</div>', unsafe_allow_html=True)


def load_uploaded_csv(uploaded_file):
    df = pd.read_csv(uploaded_file)
    required_cols = {"timestamp", "code", "top1", "top2", "top3", "scores_json"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"CSV 缺少必要列：{sorted(required_cols - set(df.columns))}")
    return df


def parse_scores_column(series):
    parsed = []
    for value in series:
        try:
            parsed.append(json.loads(value))
        except Exception:
            try:
                parsed.append(ast.literal_eval(value))
            except Exception:
                parsed.append({})
    return parsed


def render_data_page():
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("用户数据分析")
    st.write("上传历史 CSV 文件后，可查看类型分布、组合类型和分数结构。")
    uploaded = st.file_uploader("上传 CSV", type=["csv"])
    st.markdown('</div>', unsafe_allow_html=True)

    if uploaded is None:
        if CSV_PATH.exists():
            st.caption(f"当前本地保存文件：{CSV_PATH}")
        return

    try:
        df = load_uploaded_csv(uploaded)
    except Exception as exc:
        st.error(str(exc))
        return

    st.markdown('<div class="card">', unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("样本数", len(df))
    c2.metric("组合类型数", df["code"].nunique())
    c3.metric("最高频类型", df["top1"].value_counts().idxmax())
    c4.metric("平均提交题数", 60)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("TOP1 类型分布")
    dist = df["top1"].value_counts().reset_index()
    dist.columns = ["类型", "人数"]
    st.plotly_chart(px.bar(dist, x="类型", y="人数", color="类型", template="plotly_dark"), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("组合类型分布")
    combo = df["code"].value_counts().head(15).reset_index()
    combo.columns = ["组合类型", "人数"]
    st.plotly_chart(px.bar(combo, x="组合类型", y="人数", color="组合类型", template="plotly_dark"), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("维度平均得分")
    score_records = parse_scores_column(df["scores_json"])
    score_df = pd.DataFrame(score_records).fillna(0)
    if not score_df.empty:
        mean_scores = score_df.mean().reset_index()
        mean_scores.columns = ["类型", "平均分"]
        st.plotly_chart(px.bar(mean_scores, x="类型", y="平均分", color="类型", template="plotly_dark"), use_container_width=True)
    else:
        st.info("无法解析分数字段。")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("数据预览")
    st.dataframe(df.head(100), use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)


render_header()
render_home()
page = st.tabs(["测评", "数据分析"])
with page[0]:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("开始测评")
    st.write("请按顺序完成每一页，提交后生成结果并保存到本地 CSV。")
    if st.button("开始测试", type="primary"):
        st.session_state.started = True
        st.session_state.answers = {}
    st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.started:
        question_list = QUESTIONS
        total_pages = ceil(len(question_list) / 10)
        current_page = st.session_state.get("question_page", 0)
        start = current_page * 10
        end = min(start + 10, len(question_list))
        page_questions = question_list[start:end]

        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.subheader(f"答题区 · 第 {current_page + 1} 页")
        progress = (current_page + 1) / total_pages
        st.markdown(
            f"""
            <div style="margin:0.25rem 0 0.85rem;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.35rem;color:#9fb0c3;font-size:0.92rem;">
                    <span>当前进度</span>
                    <span>第 {current_page + 1} 页 / 共 {total_pages} 页 · {int(progress * 100)}%</span>
                </div>
                <div style="height:10px;background:rgba(255,255,255,0.08);border-radius:999px;overflow:hidden;border:1px solid rgba(255,255,255,0.06);">
                    <div style="width:{int(progress * 100)}%;height:100%;background:linear-gradient(90deg,#4d7cff,#7c4dff);"></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown('</div>', unsafe_allow_html=True)

        with st.form(f"assessment_form_{current_page}"):
            for item in page_questions:
                st.markdown('<div class="card">', unsafe_allow_html=True)
                st.markdown(f"**{item['id']}. {item['text']}**")
                saved = st.session_state.answers.get(item["id"])
                default = saved if saved in {"未选择", "是", "否"} else "未选择"
                options = ["未选择", "是", "否"]
                default_index = options.index(default) if default in options else 0
                choice = st.radio(
                    "",
                    options,
                    index=default_index,
                    horizontal=True,
                    key=f"q_{item['id']}",
                    label_visibility="collapsed",
                )
                st.session_state.answers[item["id"]] = choice if choice != "未选择" else None
                st.markdown('</div>', unsafe_allow_html=True)

            nav_left, nav_right = st.columns([1, 1])
            prev_clicked = nav_left.form_submit_button("上一页", disabled=current_page == 0)
            next_label = "提交并生成结果" if current_page == total_pages - 1 else "下一页"
            next_clicked = nav_right.form_submit_button(next_label, type="primary")

        if prev_clicked and current_page > 0:
            st.session_state.question_page = current_page - 1
            st.rerun()

        if next_clicked:
            answered_on_page = [st.session_state.answers.get(item["id"]) for item in page_questions]
            if any(answer not in {"是", "否"} for answer in answered_on_page):
                st.error("当前页面还有题目未完成，请先完成再继续。")
            else:
                if current_page < total_pages - 1:
                    st.session_state.question_page = current_page + 1
                    st.rerun()
                else:
                    answers = {qid: ans for qid, ans in st.session_state.answers.items() if ans in {"是", "否"}}
                    if len(answers) != len(QUESTIONS):
                        st.error("请完成全部 60 题后再提交。")
                    else:
                        scores, ranked, top_three, code, careers, descriptions = compute_result(answers)
                        payload = {
                            "timestamp": datetime.now().isoformat(timespec="seconds"),
                            "code": code,
                            "top1": top_three[0],
                            "top2": top_three[1],
                            "top3": top_three[2],
                            "scores_json": score_to_json(scores),
                        }
                        for item in QUESTIONS:
                            payload[f"q{item['id']}"] = answers[item["id"]]
                        save_response_row(payload)
                        st.success("测评完成，结果已保存到本地 CSV。")
                        render_result_dashboard(scores, ranked, top_three, code, careers, descriptions, answers)

with page[1]:
    render_data_page()
