# Strutwise

Works out the forces in a flat steel frame, how far it moves, and whether any bar would buckle.

![The example frame with the force in each bar](frame.png)

In the example, a 100 kN sideways load and a 120 kN hanging load act on a four-bar frame. The forces balance, but the diagonal carries 144.2 kN and buckles at 48.7 kN. A wider tube, 88.9 x 5.0 mm, holds it.

## Run it

```bash
pip install -r requirements.txt
python strutwise.py frame.json --figure frame.png
```

Edit `frame.json` to describe your own frame: joints in metres, bars, pinned supports, loads in kN and one tube size.

## Three ways to the same answer

| | By hand | Stiffness method | Tekla Tedds |
|---|---|---|---|
| Force in the diagonal | 144.2 kN | 144.2 kN | 144.2 kN |
| Joint C moves down | 6.71 mm | 6.72 mm | 6.7 mm |
| Joint D moves down | 4.74 mm | 4.74 mm | 4.7 mm |

The hand figures use the method of joints for forces and virtual work for movement. The program repeats the virtual work check each time it runs.

```bash
python -m unittest
```

Five tests cover forces, reactions, movement, buckling, and refusing a frame that could fall over.

## Limits

- Pin-jointed bars only, all of one tube size, with loads at the joints. Bar weight is ignored.
- The buckling check follows Eurocode 3 (curve a, S355 steel) with every safety factor set to 1.0.
- This is a study tool. A real structure needs a qualified engineer.
