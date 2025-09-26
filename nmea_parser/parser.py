import numpy as np
import time
import pynmea2
from gnuradio import gr

class blk(gr.sync_block):
    """
    NMEA Parser Block
    Вход: поток байт
    Выход: поток байт
    """
    def __init__(self, msg_delay=0.0):
        gr.sync_block.__init__(
            self,
            name="Parser",
            in_sig=[np.uint8],
            out_sig=[np.uint8]
        )

        self.buffer = ""
        self.msg_delay = msg_delay

        # Текущий объединённый пакет по timestamp
        self.current_ts = None
        self.current_record = {}

    def work(self, input_items, output_items):
        in_bytes = bytes(input_items[0])
        self.buffer += in_bytes.decode(errors="ignore")
        out_buf = bytearray()

        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            line = line.strip()
            if not line:
                continue

            d = self.parse_line(line)
            if not d:
                continue

            ts = d.get("time")
            if ts is None:
                continue

            # первый пакет
            if self.current_ts is None:
                self.current_ts = ts
                self.current_record = {}

            # если timestamp сменился — формируем старый пакет
            if ts != self.current_ts:
                record_bytes = self.build_record(self.current_record)
                out_buf.extend(record_bytes)
                self.current_ts = ts
                self.current_record = {}

            self.current_record.update(d)

        # выдаём всё, что накопилось
        n_output = min(len(output_items[0]), len(out_buf))
        output_items[0][:n_output] = np.frombuffer(out_buf[:n_output], dtype=np.uint8)

        # задержка, если задана
        if self.msg_delay > 0:
            time.sleep(self.msg_delay)

        return n_output

    def parse_line(self, line):
        d = {}
        try:
            if line.startswith('$PNVGIMU'):
                fields = line.split(',')
                if len(fields) >= 4:
                    d['time'] = fields[1]
                    d['roll'] = float(fields[2])
                    d['pitch'] = float(fields[3])
                if len(fields) >= 5:
                    d['yaw'] = float(fields[4])
            else:
                msg = pynmea2.parse(line)
                if isinstance(msg, pynmea2.types.talker.GGA):
                    d = {
                        'time': str(msg.timestamp),
                        'lat': msg.latitude,
                        'lon': msg.longitude,
                        'alt': msg.altitude,
                        'fix': msg.gps_qual
                    }
                elif isinstance(msg, pynmea2.types.talker.RMC):
                    d = {
                        'time': str(msg.timestamp),
                        'lat': msg.latitude,
                        'lon': msg.longitude,
                        'speed': msg.spd_over_grnd,
                        'course': msg.true_course,
                        'valid': 1 if msg.status == 'A' else 0
                    }
        except pynmea2.ParseError:
            return {}

        return d

    def build_record(self, record):
        if not record:
            return b""

        unix_time = int(time.time() * 1000)

        lat = record.get('lat', 0) 
        lon = record.get('lon', 0)

        ns = "N" if lat >= 0 else "S"
        ew = "E" if lon >= 0 else "W"

        fields = [
            unix_time,
            lat,
            ns,
            lon,
            ew,
            record.get('alt', 0),
            record.get('speed', 0),
            record.get('course', 0),
            record.get('vx', 0),
            record.get('vy', 0),
            record.get('pitch', 0),
            record.get('roll', 0),
            record.get('yaw', 0),
            record.get('valid', 0)
        ]
        record_str = ",".join(map(str, fields)) + "\n"
        return record_str.encode('utf-8')
