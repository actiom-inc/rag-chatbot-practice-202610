"""STEP 3: TXT資料の登録・検索と、出典を確認できるRAGチャット。"""
import streamlit as st

from practice import llm, rag, settings


def show_references(matches):
    """回答時点の検索結果を折りたたんで表示する。"""
    with st.expander("参照資料（検索されたチャンク）"):
        for match in matches:
            st.caption(f"{match['source']} / チャンク {match['chunk']}")
            st.text(match["text"])


st.set_page_config(page_title="RAGチャットボット ハンズオン", page_icon="📚")
st.title("RAGチャットボット ハンズオン")
st.caption(f"プロバイダー: {settings.PROVIDER} / モデル: {settings.active_model()}")

with st.sidebar:
    st.header("TXT資料を登録")
    uploaded = st.file_uploader("UTF-8のTXTファイルを選択", type=["txt"])
    if st.button("登録する", disabled=uploaded is None):
        try:
            text = uploaded.getvalue().decode("utf-8-sig")
            with st.spinner("資料を登録しています…"):
                count = rag.index_document(uploaded.name, text)
        except UnicodeDecodeError:
            st.error("UTF-8で保存したTXTファイルを選択してください。")
        except ValueError:
            st.error("空ではないTXTファイルを選択してください。")
        except Exception:
            st.error("登録に失敗しました。モデルの準備やDBの保存先を確認してください。")
        else:
            st.success(f"{count}チャンクを登録しました。同じ内容の再登録では重複しません。")

    try:
        st.metric("保存済みチャンク数", rag.document_count())
    except Exception:
        st.error("保存済み件数を取得できません。DBの保存先を確認してください。")

    st.subheader("資料を検索")
    with st.form("document_search"):
        query = st.text_input("検索キーワード", placeholder="申込期限")
        search = st.form_submit_button("検索する")
    if search:
        if not query.strip():
            st.info("検索キーワードを入力してください。")
        else:
            try:
                with st.spinner("資料を検索しています…"):
                    matches = rag.search_documents(query)
            except Exception:
                st.error("検索に失敗しました。モデルの準備やDBの保存先を確認してください。")
            else:
                if not matches:
                    st.info("検索結果がありません。先にTXT資料を登録してください。")
                for match in matches:
                    st.caption(f"{match['source']} / チャンク {match['chunk']}")
                    st.write(match["text"])

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("matches"):
            show_references(message["matches"])

problem = settings.check_api_settings()
if problem:
    st.error(problem)

if prompt := st.chat_input("質問を入力してください", disabled=bool(problem)):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner("回答を生成しています…"):
                matches = rag.search_documents(prompt, top_k=3)
                if matches:
                    system_prompt = rag.build_rag_system_prompt(matches)
                    messages = [
                        {"role": message["role"], "content": message["content"]}
                        for message in st.session_state.messages
                    ]
                    reply = llm.generate_reply(messages, system_prompt=system_prompt)
        except Exception:
            # APIの例外には認証情報が含まれる可能性があるため、本文は表示しない。
            st.error("回答の取得に失敗しました。API設定・通信状態・資料DBを確認して、もう一度質問してください。")
            st.session_state.messages.pop()
        else:
            if not matches:
                st.info("参照できる資料がありません。サイドバーからTXT資料を登録してから質問してください。")
                st.session_state.messages.pop()
            else:
                st.markdown(reply)
                show_references(matches)
                st.session_state.messages.append({
                    "role": "assistant", "content": reply, "matches": matches,
                })
