import threading
import time

counter = 0
lock = threading.Lock()


def add_without_lock(times):
    global counter
    for _ in range(times):
        current = counter
        time.sleep(0)
        counter = current + 1


def add_with_lock(times):
    global counter
    for _ in range(times):
        with lock:
            current = counter
            time.sleep(0)
            counter = current + 1


def run(worker, label):
    global counter
    counter = 0

    threads = [threading.Thread(target = worker, args = (1000,)) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    print(f"{label}: expected 5000, got {counter}")


run(add_without_lock, "Without Lock")
run(add_with_lock, "With Lock   ")