"""Record ES3C28P measurement and supervised walking telemetry to JSONL.
Use one of --mqtt, --http, --serial, --stdin; no movement commands ever sent.
"""
import argparse
import json
import math
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse, urlencode
from urllib.request import build_opener, ProxyHandler

IDS = [7,6,5,2,4,1,8,3]

def main():
    p = argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mqtt", nargs="?", const="mqtt://myoupip.com:1883")
    mode.add_argument("--http",metavar="ROBOT_IP",help="Read LAN telemetry directly, no MQTT broker")
    mode.add_argument("--serial",metavar="PORT")
    mode.add_argument("--stdin",action="store_true")
    p.add_argument("--topic",default="robot8dof/spider/telemetry")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    count=0
    with args.out.open("a",encoding="utf-8",buffering=1) as f:
        def consume(line):
            nonlocal count
            line=line.strip()
            if "AI_DATA " in line:line=line.split("AI_DATA ",1)[1]
            try: data=json.loads(line)
            except (ValueError,TypeError):return
            if not isinstance(data,dict):return
            if data.get("event")=="walk_stop" and isinstance(data.get("reason"),str):
                data["received_unix_s"]=time.time()
                f.write(json.dumps(data,separators=(",",":"))+"\n")
                print(f"[ROBOT STOP] {data['reason']}",flush=True)
                return
            if data.get("ids")!=IDS:return
            if data.get("read_only") is not True and not (
                data.get("read_only") is False and data.get("mode") in ("walk_lift","walk_floor")
                and data.get("action_applied") is True):return
            for k,n in (("gravity",3),("gyro_rad_s",3),("q_rad",8),("qd_rad_s",8),("target_rad",8)):
                v=data.get(k)
                if not isinstance(v,list) or len(v)!=n or not all(type(x) in (float,int) and math.isfinite(x) for x in v):return
            data["received_unix_s"]=time.time()
            f.write(json.dumps(data,separators=(",",":"))+"\n")
            count+=1
            if count%20==1:print(f"{count} frames | {data.get('mode','test')} | period {data.get('period_ms')} ms | {args.out}",flush=True)
        try:
            if args.mqtt:
                import paho.mqtt.client as mqtt
                broker=urlparse(args.mqtt)
                if broker.scheme not in ("mqtt", "mqtts") or not broker.hostname:
                    p.error("--mqtt must be mqtt://host:port or mqtts://host:port")
                client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
                if os.environ.get("ROBOT_MQTT_USERNAME"):
                    client.username_pw_set(os.environ["ROBOT_MQTT_USERNAME"],os.environ.get("ROBOT_MQTT_PASSWORD"))
                if broker.scheme=="mqtts":client.tls_set()
                def on_connect(client,userdata,flags,reason_code,properties):
                    print("MQTT connection:",reason_code,flush=True)
                    if reason_code==0:
                        client.subscribe(args.topic,qos=0)
                        print(f"[MQTT] Waiting for TEST AI / AI WALK data on {args.topic}",flush=True)
                client.on_connect=on_connect
                client.on_message=lambda client,userdata,msg:consume(msg.payload.decode("utf-8",errors="replace"))
                client.on_connect_fail=lambda *a:print("[MQTT] Connection failed; retrying...",flush=True)
                client.on_disconnect=lambda *a:print("[MQTT] Disconnected",flush=True)
                client.reconnect_delay_set(min_delay=2,max_delay=30)
                print(f"[MQTT] Connecting to {broker.hostname}...",flush=True)
                client.connect_async(broker.hostname,broker.port or (8883 if broker.scheme=="mqtts" else 1883),keepalive=30)
                try:
                    client.loop_forever(retry_first_connection=True)
                finally:
                    client.disconnect()
            elif args.http:
                base=args.http if "://" in args.http else "http://"+args.http
                parsed=urlparse(base)
                if parsed.scheme!="http" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
                    p.error("--http must be a robot IP or http://robot-ip")
                endpoint=f"{parsed.scheme}://{parsed.netloc}/api/telemetry"
                opener=build_opener(ProxyHandler({}))
                boot=after=0
                online=False
                print(f"[LAN] Connecting to {endpoint}",flush=True)
                while True:
                    try:
                        with opener.open(endpoint+"?"+urlencode(dict(boot=boot,after=after)),timeout=3) as response:
                            batch=json.loads(response.read(128*1024))
                        new_boot=int(batch["boot"])
                        if new_boot!=boot:
                            boot,after=new_boot,0
                        if not online:print("[LAN] Connected; receiving device data continuously",flush=True)
                        online=True
                        for row in batch.get("frames",[]):
                            seq=int(row["seq"])
                            if seq<=after:continue
                            if after and seq>after+1:print(f"[LAN] Missed {seq-after-1} records (device buffer overflow / network delay)",flush=True)
                            data=row["data"]
                            if isinstance(data,dict):
                                data["source"]="lan"
                                data["device_boot"]=boot
                                data["lan_seq"]=seq
                                consume(json.dumps(data))
                            after=seq
                        time.sleep(.2)
                    except (OSError,ValueError,TypeError,KeyError) as e:
                        if online:print(f"[LAN] Disconnected: {e}",flush=True)
                        else:print(f"[LAN] Waiting: {e}",flush=True)
                        online=False
                        time.sleep(2)
            elif args.serial:
                import serial
                with serial.Serial(args.serial,115200,timeout=1) as port:
                    while True:consume(port.readline().decode("utf-8",errors="replace"))
            else:
                for line in sys.stdin:consume(line)
        except KeyboardInterrupt:pass
        finally:print(f"Recorded {count} frames",flush=True)

if __name__=="__main__":main()
