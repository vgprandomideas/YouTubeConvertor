# YouTubeConvertor

Convert authorized YouTube URLs or uploaded audio/video to MP3, up to 20 hours (72000 seconds). Upload ceiling is configured to 4096 MB; actual hosting RAM and proxy limits may be lower. Streamlit buffers uploads and downloads in RAM. For 20-hour high resolution videos exceeding the limit, use dedicated disk-backed hosting or extract audio locally first. Deploy app.py on Community Cloud or install dependencies and FFmpeg and run `streamlit run app.py`. Full-duration conversions have not been tested.
