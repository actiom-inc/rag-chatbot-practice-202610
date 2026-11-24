from pathlib import Path

import streamlit as st
from practice import settings
from practice.llm import generate_reply
from practice.rag import (
    build_rag_system_prompt,
    document_count,
    index_document,
    judge_answer,
    judge_retrieval,
    load_eval_set,
    search_documents,
)

EVAL_SET_PATH = Path(__file__).resolve().parent / "samples" / "challenge" / "eval_questions.csv"
MARKS = {True: "○", False: "×", None: "－"}


def run_evaluation(eval_set: list[dict], top_k: int, strict: bool) -> list[dict]:
    """評価セットの全問を現在の設定で実行し、検索と回答をそれぞれ判定する。"""
    rows = []
    progress = st.progress(0.0, text="評価を実行中…")
    for number, item in enumerate(eval_set, start=1):
        matches = search_documents(item["question"], top_k=top_k)
        answer = generate_reply(
            [{"role": "user", "content": item["question"]}],
            system_prompt=build_rag_system_prompt(matches, strict=strict),
        )
        rows.append({
            "質問": item["question"],
            "検索": judge_retrieval(matches, item["expected_source"]),
            "回答": judge_answer(answer, item["expected_keywords"]),
            "AIの回答": answer,
            "期待キーワード": item["expected_keywords"],
            "検索されたファイル": "、".join(dict.fromkeys(m["source"] for m in matches)),
        })
        progress.progress(number / len(eval_set), text=f"評価を実行中… {number}/{len(eval_set)}")
    progress.empty()
    return rows


def show_evaluation(top_k: int, strict: bool) -> None:
    st.subheader("評価セットで自動チェック")
    st.caption(f"評価セット：{EVAL_SET_PATH.relative_to(EVAL_SET_PATH.parents[2])}（質問・期待キーワード・期待する参照ファイル）")
    try:
        eval_set = load_eval_set(EVAL_SET_PATH)
    except Exception as exc:
        st.error(f"評価セットを読み込めません: {type(exc).__name__}: {exc}")
        return
    if document_count() == 0:
        st.warning("先にサンプル資料（samplesフォルダの01〜04）を登録してください。")
        return

    st.write(f"現在の設定：検索チャンク数 {top_k} ／ 根拠がない回答を控える {'ON' if strict else 'OFF'}")
    if st.button(f"{len(eval_set)}問を実行する", type="primary"):
        try:
            rows = run_evaluation(eval_set, top_k, strict)
        except Exception as exc:
            st.error(f"評価に失敗: {type(exc).__name__}: {exc}")
            return
        search_rows = [row for row in rows if row["検索"] is not None]
        st.session_state.eval_rows = rows
        st.session_state.eval_runs.append({
            "検索チャンク数": top_k,
            "根拠がない回答を控える": "ON" if strict else "OFF",
            "検索ヒット": f"{sum(row['検索'] for row in search_rows)}/{len(search_rows)}",
            "回答の正解": f"{sum(row['回答'] for row in rows)}/{len(rows)}",
        })

    if st.session_state.eval_runs:
        st.markdown("**実行履歴（設定ごとの比較）**")
        st.dataframe(st.session_state.eval_runs, hide_index=True, width="stretch")
    if st.session_state.eval_rows:
        st.markdown("**直近の実行結果**（検索：期待するファイルが検索結果にあるか ／ 回答：期待キーワードを含むか）")
        st.dataframe(
            [{**row, "検索": MARKS[row["検索"]], "回答": MARKS[row["回答"]]} for row in st.session_state.eval_rows],
            hide_index=True,
            width="stretch",
        )
        st.caption("検索が×なら検索側、検索が○で回答が×なら回答側（またはキーワードの決め方）を疑います。")


def show_chat(top_k: int, strict: bool) -> None:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
        if message["role"] == "assistant" and message.get("sources"):
            with st.expander("検索された資料"):
                for item in message["sources"]:
                    st.caption(f"{item['source']} / チャンク{item['chunk']}")
                    st.write(item["text"])

    prompt = st.chat_input("登録資料について質問")
    if not prompt:
        return
    with st.chat_message("user"):
        st.write(prompt)
    try:
        matches = search_documents(prompt, top_k=top_k)
        if not matches:
            st.warning("先にTXTファイルを登録してください。")
            return
        context = build_rag_system_prompt(matches, strict=strict)
        # 関連資料は質問ごとに検索し、現在のターンのsystem promptに含める
        prior = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages[-6:]
        ]
        reply = generate_reply(
            [*prior, {"role": "user", "content": prompt}],
            system_prompt=context,
        )
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.session_state.messages.append({"role": "assistant", "content": reply, "sources": matches})
        with st.chat_message("assistant"):
            st.write(reply)
        with st.expander("検索された資料"):
            for item in matches:
                st.caption(f"{item['source']} / チャンク{item['chunk']}")
                st.write(item["text"])
    except Exception as exc:
        st.error(f"質問の処理に失敗: {type(exc).__name__}: {exc}")


st.set_page_config(page_title="RAGチャットボット ハンズオン", page_icon="📚")
st.title("RAGチャット（応用C：評価セットで自動チェック）")
st.caption(f"Provider: {settings.PROVIDER} / Model: {settings.active_model()}")

st.session_state.setdefault("messages", [])
st.session_state.setdefault("eval_rows", [])
st.session_state.setdefault("eval_runs", [])

with st.sidebar:
    mode = st.radio("画面", ["チャット", "評価"], horizontal=True)
    st.header("資料を登録")
    uploaded = st.file_uploader("UTF-8のTXTファイル", type=["txt"])
    if st.button("登録する", disabled=uploaded is None):
        try:
            content = uploaded.getvalue().decode("utf-8-sig")
            count = index_document(uploaded.name, content)
            st.success(f"{count}チャンクを登録しました")
        except Exception as exc:
            st.error(f"登録に失敗: {type(exc).__name__}: {exc}")
    st.metric("保存済みチャンク", document_count())
    top_k = st.slider("検索チャンク数", 1, 8, 3)
    strict = st.checkbox("資料に根拠がない回答を控える", value=True)

if mode == "評価":
    show_evaluation(top_k, strict)
else:
    show_chat(top_k, strict)
