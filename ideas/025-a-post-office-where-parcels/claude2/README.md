# The Little Post Office

Parcels ride a conveyor belt past three chutes: ★ STAR, ♥ HEART and ♦ GEM.
When a parcel is over its matching chute (the button shows ▼), press that
chute's number.

    python3 main.py          play (keys 1 2 3, q or Ctrl+C to leave)
    python3 main.py --once   one picture

Leave the keys alone and a helper does the sorting; after about ten seconds
without a key, the helper takes over again. Parcels nobody sorts end up in
the cart. Needs a 60 x 18 terminal and Python 3.
