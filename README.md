# Signed effects by position

A single measurement may map to several positions. Plotting it at one rounded coordinate can suggest more precision than the data support. This Python tool places the dot at the exact midpoint and draws a horizontal bar across the reported interval. The sign of the effect stays intact.

![A synthetic example with signed effects above and below zero. Horizontal bars mark intervals and darker points have smaller p-values.](examples/preview.svg)

This is a public adaptation of a local LiP-MS plotting script. The example is entirely synthetic. The display conventions and input format differ from the earlier script. The public version was developed with AI assistance.

## Try it

Use Python 3.9 or newer. No packages or network connection are required.

```sh
python3 site_plot.py examples/synthetic.csv plot.svg --length 121
python3 site_plot.py examples/synthetic.csv filtered.svg --length 121 --min-effect 1 --max-p 0.05
python3 -m unittest -v
```

Open the SVG in a browser. Hover over a mark to see its input values. Choose a new output filename on each run to preserve earlier figures.

## Read the input

The CSV requires exactly three columns in any order.

| Column | Meaning | Example |
| --- | --- | --- |
| position | One-based integer or inclusive interval | 23-30 |
| effect | Signed measurement on a common scale | 1.4 |
| p | Supplied raw probability in (0, 1] | 0.005 |

In the example, positions 23 through 30 share one observation. The dot appears at 26.5, above zero, with a bar spanning 23 through 30. The bar describes location. It carries no estimate of statistical uncertainty.

Use a common effect definition across rows. Convert any precomputed negative log p-values back to probabilities before plotting. The tool uses a continuous color scale based on negative log10(p), capped at 4. All p-values at or below 0.0001 share the darkest color. It performs no hypothesis tests or multiple-comparison correction.

Both optional filters include their boundaries. The x-axis extends to the last input position unless you supply a larger length. Missing positions remain blank. Repeated observations are retained and can overlap. Inspect the CSV before interpreting a dense region.
