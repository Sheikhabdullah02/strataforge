# Strataforge: which 3D printing settings make parts stronger

Which 3D-print setting makes a part stronger? Nine compression specimens were printed with different layer heights, infills and speeds, then crushed.

![Average strength for each setting: only infill shows a strong trend](main-effects.png)

## What I found

**Infill decides strength.** It explains 94% of the variation. Going from 60% to 80% infill raised average strength by 68%.

| Setting | Share of variation | p |
|---|---|---|
| Infill | 93.5% | 0.019 |
| Layer height | 4.6% | 0.29 |
| Print speed | 0.1% | 0.95 |

In this range, printing faster cost almost no strength.

## How it works

A Taguchi L9 design covers three settings at three levels in 9 prints instead of 27. The script calculates the average effect of each setting and an analysis of variance.

```bash
pip install -r requirements.txt
```

```bash
python analyse.py
```

| File | Contents |
|---|---|
| `measurements.csv` | Settings and strength of all nine prints |
| `compression-specimen.stl` | The specimen: 12.7 mm wide, 25.4 mm tall, following ASTM D695 |
| `analyse.py` | The analysis |

## Also here

[**Strutwise**](strutwise/): works out the forces in a steel frame, how far it moves and which bar would buckle.

## Limits

Each combination was printed once, so the test can't separate settings that affect each other. The original file didn't record the strength unit, though the values look like megapascals.
