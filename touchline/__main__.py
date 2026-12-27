import json
import sys
from . import audit, data, export, followup, price, score

cmd = sys.argv[1] if len(sys.argv) > 1 else ""
if cmd == "fetch":
    for m in data.split()["explore"]:
        data.fetch(m)
elif cmd in ("explore", "sealed"):
    out = getattr(score, cmd)()
    out.pop("matches")
    print(json.dumps(out, indent=1))
elif cmd == "followup":
    print(json.dumps(followup.run(), indent=1))
elif cmd == "audit":
    print(json.dumps(audit.run(), indent=1))
elif cmd == "price":
    price.main(sys.argv[2:])
elif cmd == "export":
    export.run()
elif cmd == "freeze":
    score.freeze()
else:
    sys.exit("usage: python -m touchline [price | fetch | explore | freeze | sealed | audit | followup | export]")
