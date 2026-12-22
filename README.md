# predicted-crypto-race-02

[![make.fun · predicted-crypto-race-02](https://make.fun/badge/predicted-crypto-race-02.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![rank](https://make.fun/badge/predicted-crypto-race-02/nocteaquilaeking/predicted-crypto-race-02/rank.svg)](https://make.fun/bounty/predicted-crypto-race-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)
[![reward](https://make.fun/badge/predicted-crypto-race-02/nocteaquilaeking/predicted-crypto-race-02/reward.svg)](https://make.fun/bounty/predicted-crypto-race-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-race-02)

Selat Momentum: a live crypto paper-trading bot, capped deployment, tranche entries on predicted.gg, tuned for MPPM(gamma=10): capped 30% deployment, twelve tranche entries, momentum weighting, hard left-tail stop.

## Run it

```sh
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> PLAN_JSON='[["BTC-USD",0.5],["ETH-USD",0.3],["SOL-USD",0.2]]' python3 bot.py
```

Paper trading only, no real money moves.
