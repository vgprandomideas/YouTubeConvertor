import streamlit as st
import yt_dlp
import tempfile
from pathlib import Path
from urllib.parse import urlparse
import shutil
import subprocess
import math

st.set_page_config(page_title="YouTube to MP3", page_icon="🎧")
st.title("YouTube to MP3")
st.caption("Convert authorized videos up to 20 hours.")
mode=st.radio("Source",["YouTube URL","Upload audio or video"])
url=st.text_input("YouTube video URL") if mode=="YouTube URL" else ""
uploaded=st.file_uploader("Audio or video file",type=["mp4","mkv","mov","avi","webm","mp3","wav","m4a","aac","flac","ogg","opus"]) if mode=="Upload audio or video" else None
st.caption("Large uploads require sufficient server RAM. Free cloud hosting may fail.")
rate=st.selectbox("MP3 quality (kbps)", [64,128,192,256,320], index=1)
st.caption("Output preserves the original duration. Maximum input: 20 hours.")
allowed=st.checkbox("I have permission to download this content.")
if st.button("Convert to MP3", disabled=not allowed):
    if mode=="Upload audio or video" and uploaded is None:
        st.error("Select a file first.")
    elif mode=="YouTube URL" and (urlparse(url).scheme != "https" or urlparse(url).hostname not in ("youtube.com","www.youtube.com","m.youtube.com","youtu.be")):
        st.error("Enter a valid HTTPS YouTube URL.")
    elif not shutil.which("ffmpeg"):
        st.error("FFmpeg is unavailable.")
    else:
        st.session_state.pop("mp3_result",None)
        st.session_state.pop("mp3_name",None)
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
                    if info.get("is_live") or (duration is not None and duration>72000):
                        return "Only recorded videos up to 20 hours are supported."
                    if duration is None and not incomplete:
                        return "Unable to verify duration."
                opts={"format":"bestaudio/best","noplaylist":True,"outtmpl":str(Path(tmp)/"audio.%(ext)s"),"match_filter":duration_filter,"progress_hooks":[progress],"postprocessors":[{"key":"FFmpegExtractAudio","preferredcodec":"mp3","preferredquality":str(rate)}],"js_runtimes":{"node":{}},"socket_timeout":60,"retries":3,"fragment_retries":5,"quiet":True}
                if mode=="YouTube URL":
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info=ydl.extract_info(url,download=True)
                else:
                    source=Path(tmp)/("input"+Path(uploaded.name).suffix.lower())
                    uploaded.seek(0)
                    with source.open("wb") as f:
                        shutil.copyfileobj(uploaded,f,1024*1024)
                    probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(source)],text=True)
                    duration=float(probe.strip())
                    if not math.isfinite(duration) or not 0<duration<=72000:
                        raise ValueError("File duration must be between zero and 20 hours.")
                    status.info("Encoding uploaded file...")
                    bar.progress(10)
                    subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(source),"-map","0:a:0","-vn","-c:a","libmp3lame","-b:a",str(rate)+"k",str(Path(tmp)/"audio.mp3")],check=True)
                    info={"id":Path(uploaded.name).stem}
                path=Path(tmp)/"audio.mp3"
                if not path.exists():
                    raise RuntimeError("No audio produced. Check video availability and duration.")
                if path.stat().st_size == 0:
                    raise RuntimeError("Empty output file.")
                st.caption("MP3 size: %.1f MB" % (path.stat().st_size / 1000000))
                bar.progress(100)
                status.success("Conversion complete")
                st.session_state["mp3_result"]=path.read_bytes()
                st.session_state["mp3_name"]=info.get("id","audio")+".mp3"
        except Exception as e:
            if "403" in str(e):
                st.error("YouTube refused the media request (HTTP 403). Try another authorized video or upload an original media file. Cloud server restrictions may prevent URL conversion.")
            else:
                st.error(str(e))

if "mp3_result" in st.session_state:
    st.download_button("Download MP3",data=st.session_state["mp3_result"],file_name=st.session_state["mp3_name"],mime="audio/mpeg",on_click="ignore")
    if st.button("Clear result"):
        del st.session_state["mp3_result"]
        del st.session_state["mp3_name"]
        st.rerun()
