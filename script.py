#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тест на устойчивость сетевого чата ITTOP (порт 49500).
Отправляет битые пакеты по UDP и TCP. Программа не должна падать.
Запуск:  python stress_test.py [IP] [PORT]
Пример:  python stress_test.py 127.0.0.1 49500
"""

import socket
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 49500

# Список «мусорных» полезных нагрузок
BAD_PAYLOADS = [
    b"",                                           # пустой пакет
    b"HELLO WORLD",                                # без сигнатуры ITTOP
    b"ITTOP|1|HELLO",                              # нехватка разделителей
    b"ITTOP|1|HELLO|1205",                         # нехватка разделителей
    b"ITTOP|1|HELLO|1205|Ivan",                    # нет завершающего |
    b"ITTOP|2|HELLO|1205|Ivan|",                   # неверная версия
    b"WRONG|1|HELLO|1205|Ivan|",                   # неверная сигнатура
    b"ITTOP|1|HELLO|1205|Iv|an|",                  # лишний разделитель
    b"ITTOP|1|UNKNOWN|1205|Ivan|",                 # неизвестный тип
    b"ITTOP|1|HELLO||Ivan|",                       # пустой SENDER_ID
    b"ITTOP|1|HELLO|1205||",                       # пустой NICKNAME
    b"ITTOP|1|HELLO|1205|Iv|an|",                  # | внутри nickname
    b"ITTOP|1|HELLO|1205|Ivan|" + b"A" * 5000,     # слишком длинный пакет
    b"\x00\x01\x02\x03\xff\xfe",                   # бинарный мусор
    b"ITTOP|1|MSG|1205|Ivan|" + b"x" * 10000,      # переполнение TCP-строки
]


def test_udp():
    print("=== UDP-тест (порт %d) ===" % PORT)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        for i, payload in enumerate(BAD_PAYLOADS, 1):
            try:
                sock.sendto(payload, (HOST, PORT))
                print("  [%02d] UDP отправлено %d байт" % (i, len(payload)))
            except Exception as e:
                print("  [%02d] UDP ошибка отправки: %s" % (i, e))
            time.sleep(0.05)
    finally:
        sock.close()
    print("UDP-тест завершён.\n")


def test_tcp():
    print("=== TCP-тест (порт %d) ===" % PORT)
    for i, payload in enumerate(BAD_PAYLOADS, 1):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            sock.connect((HOST, PORT))
            # Для TCP важно не завершать строку \n — проверяем таймаут/обрыв
            sock.sendall(payload)
            time.sleep(0.05)
            sock.close()
            print("  [%02d] TCP отправлено %d байт (без \\n)" % (i, len(payload)))
        except Exception as e:
            print("  [%02d] TCP ошибка: %s" % (i, e))
        time.sleep(0.05)

    # Отдельный тест: корректный заголовок, но поток без \n (должен отвалиться по таймауту)
    print("  [--] TCP: корректный MSG без \\n (ожидается таймаут на сервере)")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1.0)
        sock.connect((HOST, PORT))
        sock.sendall(b"ITTOP|1|MSG|1205|Ivan|text without newline")
        time.sleep(0.2)
        sock.close()
    except Exception as e:
        print("      ошибка: %s" % e)
    print("TCP-тест завершён.\n")


def test_tcp_handshake_garbage():
    """Проверка: клиент подключается и сразу закрывается (RST/FIN без данных)."""
    print("=== TCP: подключение и немедленный разрыв ===")
    for _ in range(5):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            sock.connect((HOST, PORT))
            sock.close()  # закрываем без отправки
        except Exception as e:
            print("  ошибка: %s" % e)
        time.sleep(0.05)
    print("Тест разрыва завершён.\n")


if __name__ == "__main__":
    print("Цель: %s:%d" % (HOST, PORT))
    print("Убедитесь, что программа-чат запущена и слушает порт %d.\n" % PORT)
    test_udp()
    test_tcp()
    test_tcp_handshake_garbage()
    print("Все тесты отправлены. Проверьте, что программа-чат всё ещё работает и не упала.")