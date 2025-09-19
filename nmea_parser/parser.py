import pmt
import pynmea2
import queue
import threading
import numpy as np
from gnuradio import gr


class blk(gr.basic_block):
    def __init__(self):
        gr.basic_block.__init__(self,
            name="Parser",
            in_sig=[np.uint8],
            out_sig=None
        )

        print("[NMEA Parser] Start work")

        self.q = queue.Queue()
        self.message_port_register_out(pmt.intern("msg_out"))
        self.set_msg_handler(pmt.intern("msg_in"), self.enqueue_msg)

        self.running = True
        self.parser_thread = threading.Thread(target=self.parse_queue, daemon=True)
        self.parser_thread.start()

    def enqueue_msg(self, input_items):
        data = input_items[0].tobytes().decode(errors="ignore")
        self.buffer += data

        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            line = line.strip()
            if line:
                self.q.put(line)

    def parse_queue(self):
        while self.running:
            try:
                line = self.q.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                d = {}
                if line.startswith('$PNVGIMU'):
                    fields = line.split(',')
                    if len(fields) >= 8:
                        d = {
                            'time': fields[1],
                            'roll': fields[2],
                            'pitch': fields[3],
                            'yaw': fields[4],
                            'ax': fields[5],
                            'ay': fields[6],
                            'az': fields[7].split('*')[0]
                        }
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
                            'course': msg.true_course
                        }

                if d:
                    # Преобразуем dict в PMT dict
                    pmt_dict = pmt.make_dict()
                    for k, v in d.items():
                        if v is None:
                            continue
                        pmt_dict = pmt.dict_add(
                            pmt_dict, pmt.intern(k), pmt.to_pmt(v)
                        )
                    self.message_port_pub(pmt.intern('msg_out'), pmt_dict)

            except pynmea2.ParseError:
                continue

    def stop(self):
        self.running = False
        self.parser_thread.join()
        print("[NMEA Parser] Stop work")
        return super().stop()
