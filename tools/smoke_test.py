#!/usr/bin/env python3
"""Plays a short real match over the network with idle players and checks every machine agrees.

Usage: python tools/smoke_test.py [path-to-godot] [--players N] [--lag MS] [--loss PERCENT]
Always use --lag 60 --loss 2 as well when you touch movement, damage or syncing.
"""
import argparse
import heapq
import json
import random
import select
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("godot", nargs="?", default="godot")
parser.add_argument("--players", type=int, default=4)
parser.add_argument("--lag", type=float, default=0, help="one-way delay in ms")
parser.add_argument("--loss", type=float, default=0, help="packets dropped, in percent")
args = parser.parse_args()
PORT = 24565  # Session.PORT

project = Path(__file__).resolve().parent.parent


def bad_network(listen_port):
    """Forwards one client's packets to the host, late and with some missing."""
    outer = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    outer.bind(("127.0.0.1", listen_port))
    inner = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    inner.bind(("127.0.0.1", 0))
    client, queue, count = None, [], 0
    while True:
        wait = max(0, queue[0][0] - time.time()) if queue else 0.5
        for sock in select.select([outer, inner], [], [], wait)[0]:
            try:
                data, source = sock.recvfrom(65535)
            except OSError:
                continue
            if sock is outer:
                client = source
            if random.random() * 100 >= args.loss:
                count += 1
                delay = args.lag * random.uniform(0.8, 1.2) / 1000
                heapq.heappush(queue, (time.time() + delay, count, sock is outer, data))
        while queue and queue[0][0] <= time.time():
            _, _, to_host, data = heapq.heappop(queue)
            if to_host:
                inner.sendto(data, ("127.0.0.1", PORT))
            elif client:
                outer.sendto(data, client)


def launch(*options):
    # A file, not a pipe: a full pipe freezes the game and looks like a network fault.
    log = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    game = subprocess.Popen(
        [args.godot, "--headless", "--path", str(project), "--", "--smoke", "--fast", *options],
        stdout=log, stderr=subprocess.STDOUT)
    game.log = log
    return game


games = [launch("--host", "--name=Host", f"--autostart={args.players}")]
time.sleep(2)
for i in range(1, args.players):
    port = PORT
    if args.lag or args.loss:
        port += i
        threading.Thread(target=bad_network, args=(port,), daemon=True).start()
    games.append(launch(f"--join=127.0.0.1:{port}", f"--name=Player{i}"))

results, failed = [], False
deadline = time.time() + 90
for i, game in enumerate(games):
    try:
        game.wait(timeout=max(1, deadline - time.time()))
    except subprocess.TimeoutExpired:
        game.kill()
        game.wait()
        print(f"game {i}: timed out")
        failed = True
    game.log.seek(0)
    output = game.log.read()
    errors = [line for line in output.splitlines() if "ERROR" in line]
    found = [line for line in output.splitlines() if line.startswith("SMOKE_RESULT ")]
    if errors or not found:
        failed = True
        print(f"game {i}: {len(errors)} errors, {'no ' if not found else ''}result")
        print("\n".join(line for line in output.splitlines() if line.startswith("SMOKE ")))
        print(output[-3000:])
    if found:
        results.append(json.loads(found[0].removeprefix("SMOKE_RESULT ")))

# Survivors are still running around, so machines may differ by a few network ticks.
positions = [r.pop("positions") for r in results]
for result in results:
    for countdown in ("next_deal", "hold_left", "runner_pick_left"):
        result.pop(countdown, None)  # Each machine counts these down by itself between snapshots.
for other in positions[1:]:
    for player, at in positions[0].items():
        if min(at[1], other[player][1]) < -10:
            continue  # Fell off the map after the fight ended; harmless.
        gap = max(abs(a - b) for a, b in zip(at, other[player]))
        limit = 3.0 if results[0]["players"][player]["alive"] else 0.05
        if gap > limit:
            failed = True
            print(f"player {player} is {gap:.2f} m apart between machines (limit {limit})")

if len(results) == args.players and all(r == results[0] for r in results):
    print("All games agree:", json.dumps(results[0])[:600])
else:
    failed = True
    print("Games disagree or are missing a result")
print("SMOKE TEST", "FAILED" if failed else "PASSED")
sys.exit(failed)
