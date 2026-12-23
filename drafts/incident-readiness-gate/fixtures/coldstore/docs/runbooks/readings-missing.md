# No readings from a room

1. Is it one room or all of them? Look at `https://dash.example.org/rooms`.
2. One room: call the warden and ask for the temperature on the door.
3. All the rooms: restart the worker with `ops/restart.sh worker`.
4. Send the readings that were lost again with `ops/replay-readings.sh --since <time>`.
