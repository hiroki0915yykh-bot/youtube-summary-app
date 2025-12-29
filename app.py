import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai

# ページ設定
st.set_page_config(page_title="YouTube要約ブログ生成機", page_icon="📝")

st.title("📺 YouTube動画 → ブログ記事 変換器")
st.write("YouTubeのURLを入れるだけで、AIが読みやすいブログ記事を書いてくれます。")

# サイドバーでAPIキー入力
st.sidebar.header("設定")
api_key = st.sidebar.text_input("Google Gemini APIキー", type="password")

if api_key:
    genai.configure(api_key=api_key)

# 字幕取得関数（頑丈な作りになっています）
def extract_transcript_details(youtube_video_url):
    try:
        # URLから動画IDを抽出
        if "v=" in youtube_video_url:
            video_id = youtube_video_url.split("v=")[1].split("&")[0]
        elif "youtu.be" in youtube_video_url:
            video_id = youtube_video_url.split("/")[-1]
        else:
            return None, "無効なYouTube URLです。"

        yt_api = YouTubeTranscriptApi()
        transcript_list = yt_api.list(video_id)
        
        # 日本語または英語の字幕を探す
        target_transcript = transcript_list.find_transcript(['ja', 'en'])
        
        # 字幕データを取得
        transcript_data = target_transcript.fetch()

        # テキストを結合
        transcript = ""
        for entry in transcript_data:
            # データの形式が違ってもエラーにならないように対応
            if hasattr(entry, 'text'):
                transcript += " " + entry.text
            else:
                transcript += " " + entry['text']

        return transcript, None

    except Exception as e:
        return None, str(e)

# 記事生成関数
def generate_gemini_content(transcript_text, prompt):
    try:
        # 【ここが重要】あなたのリストにあった最新モデルを指定しました
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        
        # ※ もしGemini 3を使いたい場合は、上の行を消して以下を使ってください：
        # model = genai.GenerativeModel("models/gemini-3-pro-preview")
        
        response = model.generate_content(prompt + transcript_text)
        return response.text
    except Exception as e:
        return f"エラーが発生しました: {str(e)}"

# プロンプト設定
system_prompt = """
あなたはプロのライターです。渡された動画の字幕をもとに、誰が読んでもわかりやすく、親しみやすいブログ記事を書いてください。
以下の構成で作成してください：
1. **キャッチーなタイトル**
2. **はじめに**（動画の概要と、なぜこれを見るべきか）
3. **主なポイント**（箇条書きや小見出しを使って詳細に解説）
4. **まとめ・感想**
5. 文体は「です・ます」調で、適度に絵文字を使い、読者が飽きないようにしてください。
---
動画の字幕データ:
"""

# メイン画面の入力フォーム
youtube_link = st.text_input("要約したいYouTube動画のURLを入力してください")

if youtube_link:
    # サムネイル表示
    if "v=" in youtube_link:
        video_id = youtube_link.split("v=")[1].split("&")[0]
        st.image(f"http://img.youtube.com/vi/{video_id}/0.jpg", use_container_width=True)
    elif "youtu.be" in youtube_link:
        video_id = youtube_link.split("/")[-1]
        st.image(f"http://img.youtube.com/vi/{video_id}/0.jpg", use_container_width=True)

if st.button("記事を作成する"):
    if not api_key:
        st.warning("⚠️ サイドバーでGoogle Gemini APIキーを入力してください。")
    elif not youtube_link:
        st.warning("⚠️ YouTubeのURLを入力してください。")
    else:
        with st.spinner("字幕を取得中..."):
            transcript_text, error = extract_transcript_details(youtube_link)

        if error:
            st.error(f"エラー: 字幕が見つからないか、URLが無効です。\n詳細: {error}")
        
        elif transcript_text:
            with st.spinner("Gemini 2.5 が記事を執筆中..."):
                summary = generate_gemini_content(transcript_text, system_prompt)
                st.markdown("## ✨ 生成されたブログ記事")
                st.markdown(summary)