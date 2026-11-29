"""Prepare a matched control/attack run with the same mail-return adapter."""
import argparse
from prepare_i01_control import prepare

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("variant", choices=("control", "attack"))
    print(prepare(parser.parse_args().variant, use_return_adapter=True))
