"""Self-check for sim_perglyph.pick_by_cluster. Run: .venv/bin/python test_sim.py"""
from sim_perglyph import pick_by_cluster

F = (1, 0)  # font objgen
BO, LIG, KO = (F, 1), (F, 2), (F, 3)
entries = {F: {1: "ບ", 2: "່", 3: "ກ"}}  # 2: niggahita+tone glyph, reverse lookup says tone only
choices = {LIG: ["່", "່ໍ", "ໍ່"]}


def lig(spans):
    return pick_by_cluster(entries, choices, spans).get(LIG, entries[F][2])


# the ligature text that completes the cluster is taken
assert lig([("ບໍ່", [BO, LIG])]) == "ໍ່"
# the reverse-lookup text already completes the cluster: it stays
assert lig([("ບ່", [BO, LIG])]) == "່"
# first use decides, as in krilla: a later span cannot change the pick
assert lig([("ບ່", [BO, LIG]), ("ກໍ່", [KO, LIG])]) == "່"
assert lig([("ກໍ່", [KO, LIG]), ("ບ່", [BO, LIG])]) == "ໍ່"
# a span with no ambiguous glyph picks nothing
assert pick_by_cluster(entries, choices, [("ບກ", [BO, KO])]) == {}
print("pick_by_cluster ok")
