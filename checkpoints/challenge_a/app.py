import streamlit as st
from practice import settings
from practice.llm import generate_reply
from practice.rag import document_count, index_document, search_documents, build_rag_system_prompt

REWRITE_PROMPT = (
    "あなたは資料検索用の質問文を作る係です。会話履歴と最新の質問を読み、"
    "最新の質問を、履歴を読まなくても意味が通じる1文の日本語の質問に書き換えてください。"
    "「それ」「その」などの指示語や省略された言葉は、履歴に出てきた具体的な言葉に置き換えます。"
    "質問には答えず、書き換えた質問文だけを出力してください。"
)


def rewrite_query(history: list[dict], question: str) -> str:
    """会話履歴を使い、検索に使う質問を単独で意味が通じる文に書き換える。"""
    if not history:
        return question
    transcript = "\n".join(
        f"{'ユーザー' if item['role'] == 'user' else 'AI'}: {item['content']}"
        for item in history
    )
    rewritten = generate_reply(
        [{"role": "user", "content": f"会話履歴:\n{transcript}\n\n最新の質問: {question}"}],
        system_prompt=REWRITE_PROMPT,
    ).strip()
    return rewritten or question


def show_sources(sources: list[dict], search_query: str) -> None:
    st.caption(f"検索に使った質問：{search_query}")
    with st.expander("検索された資料"):
        for item in sources:
            st.caption(f"{item['source']} / チャンク{item['chunk']}")
            st.write(item["text"])


st.set_page_config(page_title="RAGチャットボット ハンズオン", page_icon="📚")
st.title("RAGチャット（応用A：会話を踏まえた検索）")
st.caption(f"Provider: {settings.PROVIDER} / Model: {settings.active_model()}")

with st.sidebar:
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
    use_rewrite = st.checkbox("会話の流れを踏まえて検索する", value=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
    if message["role"] == "assistant" and message.get("sources"):
        show_sources(message["sources"], message.get("search_query", ""))

prompt = st.chat_input("登録資料について質問")
if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    try:
        prior = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages[-6:]
        ]
        # 検索には書き換えた質問を使い、回答生成には元の質問と履歴を渡す
        search_query = rewrite_query(prior, prompt) if use_rewrite else prompt
        matches = search_documents(search_query, top_k=top_k)
        if not matches:
            st.warning("先にTXTファイルを登録してください。")
        else:
            context = build_rag_system_prompt(matches, strict=strict)
            reply = generate_reply(
                [*prior, {"role": "user", "content": prompt}],
                system_prompt=context,
            )
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.messages.append({
                "role": "assistant",
                "content": reply,
                "sources": matches,
                "search_query": search_query,
            })
            with st.chat_message("assistant"):
                st.write(reply)
            show_sources(matches, search_query)
    except Exception as exc:
        st.error(f"質問の処理に失敗: {type(exc).__name__}: {exc}")
