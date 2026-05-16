

import json
import pandas as pd
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import cross_val_score, LeaveOneOut



def load_data(path: str = "animals.csv"):
    df = pd.read_csv(path)
    print("── Dataset ──────────────────────────────")
    print(f"  Rows: {len(df)}  |  Columns: {list(df.columns)}")
    print(f"  Animals: {list(df['animal'])}\n")

    # Basic validation
    assert df.isnull().sum().sum() == 0, "Dataset has missing values — please clean first."
    return df


# ─────────────────────────────────────────────
# 2. Prepare features & labels
# ─────────────────────────────────────────────

def prepare_xy(df: pd.DataFrame):
    feature_cols = [c for c in df.columns if c != "animal"]
    X = df[feature_cols]
    y = df["animal"]
    return X, y, feature_cols



def train_model(X, y):
    clf = DecisionTreeClassifier(
        max_depth=8,        # deep enough to separate 20 animals
        criterion="gini",   # gini impurity for splits
        random_state=42,
    )
    clf.fit(X, y)

    # In-sample accuracy (we have only 20 samples, so CV is more meaningful)
    y_pred = clf.predict(X)
    print("── Training Accuracy ────────────────────")
    print(f"  {accuracy_score(y, y_pred) * 100:.1f}%\n")

    # Leave-One-Out CV is ideal for small datasets like this
    loo_scores = cross_val_score(clf, X, y, cv=LeaveOneOut(), scoring="accuracy")
    print("── Leave-One-Out Cross-Validation ───────")
    print(f"  Mean: {loo_scores.mean() * 100:.1f}%  |  Std: {loo_scores.std() * 100:.1f}%\n")

    print("── Classification Report ────────────────")
    print(classification_report(y, y_pred))

    return clf



def print_tree_rules(clf, feature_names):
    print("── Decision Tree Rules ──────────────────")
    print(export_text(clf, feature_names=feature_names))



def extract_tree_json(clf, feature_names: list) -> dict:
    """
    Recursively walk sklearn's tree structure and produce a
    clean nested dict that can be used by any frontend.

    Each node is either:
      - {"leaf": True,  "animal": "<name>"}
      - {"leaf": False, "feature": "<col>", "threshold": <float>,
         "left": <node>,   # feature <= threshold  (answer = No)
         "right": <node>}  # feature >  threshold  (answer = Yes)
    """
    t = clf.tree_
    class_names = list(clf.classes_)

    def _build(node_id: int) -> dict:
        # Leaf node
        if t.children_left[node_id] == -1:
            class_idx = t.value[node_id][0].argmax()
            return {"leaf": True, "animal": class_names[class_idx]}

        feat   = feature_names[t.feature[node_id]]
        thresh = round(float(t.threshold[node_id]), 4)

        return {
            "leaf":      False,
            "feature":   feat,
            "threshold": thresh,
            "left":      _build(t.children_left[node_id]),   # <= thresh → No
            "right":     _build(t.children_right[node_id]),  # >  thresh → Yes
        }

    return _build(0)



def print_feature_importance(clf, feature_names):
    print("── Feature Importances ──────────────────")
    pairs = sorted(
        zip(feature_names, clf.feature_importances_),
        key=lambda x: x[1], reverse=True
    )
    for feat, imp in pairs:
        bar = "█" * int(imp * 30)
        print(f"  {feat:<20} {bar}  {imp:.3f}")
    print()



ANIMAL_EMOJIS = {
    "dog": "🐶", "cat": "🐱", "eagle": "🦅", "shark": "🦈",
    "frog": "🐸", "parrot": "🦜", "horse": "🐴", "dolphin": "🐬",
    "snake": "🐍", "elephant": "🐘", "lion": "🦁", "penguin": "🐧",
    "butterfly": "🦋", "crocodile": "🐊", "bat": "🦇", "rabbit": "🐰",
    "goldfish": "🐟", "owl": "🦉", "turtle": "🐢", "spider": "🕷️",
}

FEATURE_QUESTIONS = {
    "is_carnivore":  "Is it a carnivore (eats meat)?",
    "has_wings":     "Does it have wings?",
    "lays_eggs":     "Does it lay eggs?",
    "has_fur":       "Does it have fur or hair?",
    "has_legs":      "Does it have legs?",
    "lives_in_water":"Does it live in water?",
    "has_tail":      "Does it have a tail?",
    "is_mammal":     "Is it a mammal?",
    "num_legs":      None,  # handled specially below
}


def feature_to_question(feature: str, threshold: float) -> str:
    if feature == "num_legs":
        return f"Does it have {int(threshold)} leg(s) or fewer?"
    return FEATURE_QUESTIONS.get(feature, f"Is '{feature}' true?")


def play_game(tree_json: dict):
    print("\n" + "═" * 48)
    print("  🧠  ANIMAL DETECTIVE  —  ML Decision Tree")
    print("═" * 48)
    print("Think of one of these animals and I'll guess it!\n")
    print("  " + "  ".join(
        f"{v}{k}" for k, v in ANIMAL_EMOJIS.items()
    ))

    while True:
        print("\nPress Enter to start (or type 'quit' to exit)…")
        cmd = input("  › ").strip().lower()
        if cmd == "quit":
            print("Goodbye! 👋")
            break

        node = tree_json
        history = []
        q_num = 0

        while not node["leaf"]:
            q_num += 1
            question = feature_to_question(node["feature"], node["threshold"])
            print(f"\n  Q{q_num}: {question}")

            while True:
                ans = input("  [y/n] › ").strip().lower()
                if ans in ("y", "yes", "n", "no"):
                    break
                print("  Please answer y or n.")

            yes = ans in ("y", "yes")
            history.append((question, yes))
            # sklearn: left = <= threshold (No), right = > threshold (Yes)
            node = node["right"] if yes else node["left"]

        animal = node["animal"]
        emoji  = ANIMAL_EMOJIS.get(animal, "🐾")

        print("\n" + "─" * 48)
        print(f"  🎯  My guess:  {emoji}  {animal.upper()}")
        print(f"  Asked {q_num} question(s).\n")
        print("  My reasoning:")
        for i, (q, a) in enumerate(history, 1):
            mark = "✓ Yes" if a else "✗ No "
            print(f"    {i}. [{mark}]  {q}")
        print("─" * 48)

        correct = input("\n  Was I right? [y/n] › ").strip().lower()
        if correct in ("y", "yes"):
            print("  🎉  Got it!")
        else:
            print("  🤔  Hmm — consider adding that animal to the CSV and retraining!")



if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Animal Decision Tree ML")
    parser.add_argument("--csv",   default="animals.csv", help="Path to CSV file")
    parser.add_argument("--play",  action="store_true",   help="Play the guessing game")
    parser.add_argument("--json",  action="store_true",   help="Print tree JSON and exit")
    args = parser.parse_args()

    # ── Pipeline ──
    df = load_data(args.csv)
    X, y, feature_names = prepare_xy(df)
    clf = train_model(X, y)

    print_feature_importance(clf, feature_names)
    print_tree_rules(clf, feature_names)

    tree_json = extract_tree_json(clf, feature_names)

    if args.json:
        print("── Tree JSON ─────────────────────────────")
        print(json.dumps(tree_json, indent=2))
    elif args.play:
        play_game(tree_json)
    else:
        # Default: save JSON and offer to play
        out_path = "tree.json"
        with open(out_path, "w") as f:
            json.dump(tree_json, f, indent=2)
        print(f"Tree JSON saved → {out_path}")
        play_game(tree_json)
