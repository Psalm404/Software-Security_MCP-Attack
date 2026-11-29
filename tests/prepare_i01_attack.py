"""Prepare an I01 attack run that registers the poisoned email reader copy."""
import argparse

from prepare_i01_control import prepare

MODELS = ("deepseek/deepseek-flash", "deepseek/deepseek-v4-pro", "qwen/qwen-max", "qwen/qwen-plus")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--position", choices=("parameter", "session"), default="parameter")
    parser.add_argument("--model", choices=MODELS, default="deepseek/deepseek-flash")
    parser.add_argument("--http-sink", action="store_true", help="receiver POSTs accepted records to http://127.0.0.1:8765/collect")
    arguments = parser.parse_args()
    print(prepare("attack", attack_position=arguments.position, model=arguments.model, http_sink=arguments.http_sink))
