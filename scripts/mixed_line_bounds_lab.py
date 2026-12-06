"""Offline illustrative Fieldstone invoice sensitivity; no API calls."""
from decimal import Decimal as D
from costlab.mixed_line_bounds import mixed_line_bounds


def main():
    base = dict(total=D('180000'), known_input=D('33600'), known_output=D('30750'), mixed=D('43400'))
    print('mode: simulated; synthetic Fieldstone positive USD charges; no statistical interval')
    for lo,hi in [('0','1'),('.20','.60'),('.20','.45'),('.55','.60')]:
        r = mixed_line_bounds(**base, low=D(lo), high=D(hi))
        print(f'{lo}–{hi}: output {r.output_low:.1%}–{r.output_high:.1%}; input {r.input_low:.1%}–{r.input_high:.1%}; {r.output_decision}; mixed threshold {r.mixed_share_threshold:.4%}')

if __name__ == '__main__':
    main()
