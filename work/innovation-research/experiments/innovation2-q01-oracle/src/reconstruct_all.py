"""Dispatch all proposals to the unchanged B3 entry point, including native rejects."""
import ast
import inspect
from pathlib import Path
import sys
from textwrap import dedent

WAVE7 = Path(__file__).resolve().parents[2] / "innovation2-wave7"
sys.path.insert(0, str(WAVE7 / "src"))
from shared_geometry import SharedBootstrap, pipeline


class AllProposals(SharedBootstrap):
    def wrap_endpoint(self, original):
        tree = ast.parse(dedent(inspect.getsource(original)))
        body = tree.body[0].body
        branch, = [node for node in body if isinstance(node, ast.If)]
        if ast.unparse(branch.test) != "job['status'] == 'EOS' and job['native_parse']":
            raise RuntimeError("Frozen dispatcher's admission condition changed")
        # Retain the B3 worker's own native/EOS guard and its skip receipt.
        body[body.index(branch):body.index(branch) + 1] = branch.body
        scope = dict(original.__globals__)
        exec(compile(ast.fix_missing_locations(tree), original.__code__.co_filename, "exec"), scope)
        return super().wrap_endpoint(scope[original.__name__])


if __name__ == "__main__":
    pipeline(bootstrap_class=AllProposals)
