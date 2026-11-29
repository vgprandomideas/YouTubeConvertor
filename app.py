import streamlit as st
import yt_dlp
import tempfile
from pathlib import Path
from urllib.parse import urlparse
import shutil

st.set_page_config(page_title="YouTube to MP3", page_icon="🎧")
st.title("YouTube to MP3")
st.caption("Convert authorized videos up to 10 hours.")
url=st.text_input("YouTube video URL")
rate=st.selectbox("MP3 quality (kbps)", [64,128,192,256,320], index=1)
st.caption("10-hour output: approximately %d MB" % (rate*4.5))
allowed=st.checkbox("I have permission to download this content.")
if st.button("Convert to MP3", disabled=not allowed):
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in ("youtube.com","www.youtube.com","m.youtube.com","youtu.be"):
        st.error("Enter a valid HTTPS YouTube URL.")
    elif not shutil.which("ffmpeg"):
        st.error("FFmpeg is unavailable.")
    else:
        bar=st.progress(0)
        status=st.empty()
        def progress(d):
            if d["status"]=="downloading":
                total=d.get("total_bytes") or d.get("total_bytes_estimate")
                if total:
                    bar.progress(min(85,int(85*d.get("downloaded_bytes",0)/total)))
            elif d["status"]=="finished":
                bar.progress(90)
                status.info("Encoding MP3...")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                def duration_filter(info, *, incomplete=False):
                    duration=info.get("duration")
                    if info.get("is_live") or (duration is not None and duration>36000):
                        return "Only recorded videos up to 10 hours are supported."
                    if duration is None and not incomplete:
                        return "Unable to verify duration."
                opts={"format":"bestaudio/best","noplaylist":True,"outtmpl":str(Path(tmp)/"audio.%(ext)s"),"match_filter":duration_filter,"progress_hooks":[progress],"postprocessors":[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":str(rate)}],"socket_timeout":60,"retries":3,"quiet":True}
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info=ydl.extract_info(url,download=True)
                path=Path(tmp)/"audio.mp3"
                if not path.exists():
                    raise RuntimeError("No audio produced. Check video availability and duration.")
                bar.progress(100)
                status.success("Conversion complete")
                st.download_button("Download MP3",data=path.read_bytes(),file_name=(info.get("id","audio")+".mp3"),mime="audio/mpeg")
        except Exception as e:
            st.error(str(e))
