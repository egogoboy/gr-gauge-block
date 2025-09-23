import pmt
import queue
import threading
import numpy as np
import time
from gnuradio import gr
import pynmea2


class blk(gr.sync_block):
    def __init__(self, msg_delay=0.0):
        gr.sync_block.__init__(
            self,
            name="Parser",
            in_sig=[np.uint8],   # потоковый вход байтов
            out_sig=None         # нет потокового выхода
        )

        print("[PARSER] Start work")

        # Буфер для накопления текста из байтового потока
        self.buffer = ""
        self.q = queue.Queue()

        # Только выходной message-порт
        self.message_port_register_out(pmt.intern("msg_out"))

        # Флаг и поток парсера
        self.running = True
        self.parser_thread = threading.Thread(
            target=self.parse_queue,
            daemon=True
        )

        self.msg_delay = msg_delay
        self.parser_thread.start()

    # GNU Radio будет вызывать этот метод при поступлении байтов
    def work(self, input_items, output_items):
        data = bytes(input_items[0])  # превращаем numpy.uint8[] в bytes
        self.buffer += data.decode(errors="ignore")

        # Вычленяем целые строки
        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            line = line.strip()
            if line:
                self.q.put(line)

        return len(input_items[0])

    # Поток-парсер
    def parse_queue(self):
        while self.running:
            try:
                line = self.q.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                fields = line.split(',')
                d = {
                    'time': fields[0] if len(fields) > 0 else "",
                    'lat': fields[1] if len(fields) > 1 else "",
                    'lon': fields[3] if len(fields) > 3 else "",
                    'alt': fields[5] if len(fields) > 5 else "",
                    'sog': fields[6] if len(fields) > 6 else "",
                    'cog': fields[7] if len(fields) > 7 else "",
                    'vx': fields[8] if len(fields) > 8 else "",
                    'vy': fields[9] if len(fields) > 9 else "",
                    'pitch': fields[10] if len(fields) > 10 else "",
                    'roll': fields[11] if len(fields) > 11 else "",
                    'yaw': fields[12] if len(fields) > 12 else ""
                }

                if d:
                    pmt_dict = pmt.make_dict()
                    for k, v in d.items():
                        if isinstance(v, (int, float)):
                            val_pmt = pmt.from_double(float(v))
                        elif isinstance(v, str):
                            val_pmt = pmt.intern(v)
                        else:
                            val_pmt = pmt.to_pmt(v)

                        pmt_dict = pmt.dict_add(
                            pmt_dict, pmt.intern(k), val_pmt
                        )

                    self.message_port_pub(pmt.intern('msg_out'), pmt_dict)
                time.sleep(self.msg_delay)

            except pynmea2.ParseError:
                continue

    def stop(self):
        self.running = False
        self.parser_thread.join()
        print("[PARSER] Stop work")
        return super().stop()
