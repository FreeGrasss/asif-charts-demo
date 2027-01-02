F=https://github.com/FreeGrasss/asif-globe/releases/download/weather/Arctic_Weather_Forecast_Jan_1_-_Jan_4_2027.mp4; O=$PWD; cd /tmp; curl -sL -o f.mp4 $F
for t in $(seq 40 2 76); do ffmpeg -y -loglevel error -ss $t -i f.mp4 -frames:v 1 -vf scale=640:-2 -q:v 4 $O/k_$t.jpg; done
ffmpeg -y -loglevel error -i f.mp4 -vf "fps=1/2,scale=320:-2,tile=8x13" -frames:v 1 -q:v 4 $O/sheet.jpg; mkdir -p x; for t in 52 54 56 58 60 62 64; do ffmpeg -y -loglevel error -ss $t -i f.mp4 -frames:v 1 -q:v 2 $O/big_$t.jpg; done
