import streamlit as st
from practice import settings
from practice.llm import generate_reply
from practice.rag import (
    build_rag_system_prompt,
    delete_document,
    document_count,
    index_document,
    list_documents,
    search_documents,
)

st.set_page_config(page_title="RAGチャットボット ハンズオン", page_icon="📚")
st.title("RAGチャット（応用B：資料の一覧・削除・更新）")
st.caption(f"Provider: {settings.PROVIDER} / Model: {settings.active_model()}")

with st.sidebar:
    st.header("資料を登録")
    uploaded = st.file_uploader("UTF-8のTXTファイル", type=["txt"])
    if st.button("登録する", disabled=uploaded is None):
        try:
            content = uploaded.getvalue().decode("utf-8-sig")
            count = index_document(uploaded.name, content)
            st.success(f"{count}チャンクを登録しました（同名の資料は置き換え）")
        except Exception as exc:
            st.error(f"登録に失敗: {type(exc).__name__}: {exc}")
    st.metric("保存済みチャンク", document_count())

    st.subheader("登録済みの資料")
    documents = list_documents()
    if not documents:
        st.caption("まだ登録されていません")
    for document in documents:
        name_col, button_col = st.columns([3, 1], vertical_alignment="center")
        name_col.write(f"{document['source']}（{document['chunks']}チャンク）")
        if button_col.button("削除", key=f"delete-{document['source']}"):
            delete_document(document["source"])
            st.rerun()

    st.subheader("検索・回答の設定")
    top_k = st.slider("検索チャンク数", 1, 8, 3)
    strict = st.checkbox("資料に根拠がない回答を控える", value=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
    if message["role"] == "assistant" and message.get("sources"):
        with st.expander("検索された資料"):
            for item in message["sources"]:
                st.caption(f"{item['source']} / チャンク{item['chunk']}")
                st.write(item["text"])

prompt = st.chat_input("登録資料について質問")
if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    try:
        matches = search_documents(prompt, top_k=top_k)
        if not matches:
            st.warning("先にTXTファイルを登録してください。")
        else:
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
