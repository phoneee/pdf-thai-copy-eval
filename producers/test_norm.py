"""Self-check for the SARA AM tier in matrix.norm_t. Run: .venv/bin/python test_norm.py"""
from matrix import norm_t


def same(a, b):
    return norm_t(a, "am") == norm_t(b, "am")


assert same("กำ", "กํา")                          # plain SARA AM
assert same("ก่ำ", "กํ่า")                     # tone: NIKHAHIT moved before it
assert same("ก๎ำ", "กํ๎า")           # YAMAKKAN, from sara-am.tests
assert same("กั้ำ", "กํั้า")  # run of two above marks
assert same("ຄ່ຳ", "ຄໍ່າ")                     # Lao
assert not same("ก่ำ", "กา่")                             # a moved tone is still a failure
assert norm_t("ก็ำ", "chars") == norm_t("ก\u0E4D \u0E47\u0E32", "chars")  # space inside the cluster
print("norm_t ok")
