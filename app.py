
import json
import os
import streamlit as st

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Animal Detective",
    page_icon="🔍",
    layout="centered",
)

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

h1 { font-family: 'Playfair Display', serif !important; font-size: 2.8rem !important; }

div[data-testid="stButton"] > button {
    width: 100%;
    border-radius: 12px;
    font-family: 'DM Sans', sans-serif;
    font-weight: 500;
    font-size: 1rem;
    padding: 0.6rem 1rem;
    transition: opacity 0.15s;
}

div[data-testid="stButton"] > button:hover { opacity: 0.85; }

.pill-row {
    display: flex; flex-wrap: wrap; gap: 7px; margin-bottom: 1.5rem;
}
.pill {
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 999px;
    padding: 4px 13px;
    font-size: 13px;
    color: #9ca3af;
}
.pill.active {
    border-color: #f0c040;
    color: #f0c040;
    background: rgba(240,192,64,0.1);
}

.question-box {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1.25rem;
}

.history-item {
    display: flex; align-items: flex-start; gap: 8px;
    font-size: 13px; color: #9ca3af; margin-bottom: 6px;
}
.badge {
    border-radius: 999px; padding: 2px 9px;
    font-size: 11px; font-weight: 600; white-space: nowrap;
}
.badge-yes { background: rgba(63,185,80,0.15); color: #3fb950; }
.badge-no  { background: rgba(248,81,73,0.12); color: #f85149; }

.result-card {
    text-align: center;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 2rem 1.5rem;
    margin-bottom: 1.25rem;
}
.result-emoji { font-size: 5rem; line-height: 1.1; }
.result-name  {
    font-family: 'Playfair Display', serif;
    font-size: 2.2rem;
    font-weight: 900;
    color: #f0c040;
}
.win-box {
    background: rgba(240,192,64,0.1);
    border: 1px solid rgba(240,192,64,0.3);
    border-radius: 12px;
    padding: 0.9rem;
    text-align: center;
    color: #f0c040;
    font-weight: 500;
    margin-bottom: 1rem;
}
.lose-box {
    background: rgba(248,81,73,0.08);
    border: 1px solid rgba(248,81,73,0.25);
    border-radius: 12px;
    padding: 0.9rem;
    text-align: center;
    color: #f85149;
    font-size: 0.9rem;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)


# ── Animal metadata ───────────────────────────────────────────────────────────
ANIMALS = {
    "dog": "🐶", "cat": "🐱", "eagle": "🦅", "shark": "🦈",
    "frog": "🐸", "parrot": "🦜", "horse": "🐴", "dolphin": "🐬",
    "snake": "🐍", "elephant": "🐘", "lion": "🦁", "penguin": "🐧",
    "butterfly": "🦋", "crocodile": "🐊", "bat": "🦇", "rabbit": "🐰",
    "goldfish": "🐟", "owl": "🦉", "turtle": "🐢", "spider": "🕷️",
}

FEATURE_QUESTIONS = {
    "is_carnivore":   "Is it a carnivore (eats meat primarily)?",
    "has_wings":      "Does it have wings?",
    "lays_eggs":      "Does it lay eggs?",
    "has_fur":        "Does it have fur or hair?",
    "has_legs":       "Does it have legs?",
    "lives_in_water": "Does it live primarily in water?",
    "has_tail":       "Does it have a tail?",
    "is_mammal":      "Is it a mammal?",
}


def feature_to_question(feature: str, threshold: float) -> str:
    if feature == "num_legs":
        return f"Does it have {int(threshold)} leg(s) or fewer?"
    return FEATURE_QUESTIONS.get(feature, f"Is '{feature}' true?")


# ── Tree loader ───────────────────────────────────────────────────────────────
FALLBACK_TREE = {"leaf":False,"feature":"has_wings","threshold":0.5,"left":{"leaf":False,"feature":"is_mammal","threshold":0.5,"left":{"leaf":False,"feature":"lays_eggs","threshold":0.5,"left":{"leaf":False,"feature":"lives_in_water","threshold":0.5,"left":{"leaf":True,"animal":"spider"},"right":{"leaf":False,"feature":"has_legs","threshold":0.5,"left":{"leaf":True,"animal":"snake"},"right":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"turtle"},"right":{"leaf":True,"animal":"crocodile"}}}},"right":{"leaf":False,"feature":"lives_in_water","threshold":0.5,"left":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"goldfish"},"right":{"leaf":True,"animal":"shark"}},"right":{"leaf":False,"feature":"has_legs","threshold":0.5,"left":{"leaf":True,"animal":"snake"},"right":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"frog"},"right":{"leaf":True,"animal":"crocodile"}}}}},"right":{"leaf":False,"feature":"has_legs","threshold":0.5,"left":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"dolphin"},"right":{"leaf":True,"animal":"dolphin"}},"right":{"leaf":False,"feature":"lives_in_water","threshold":0.5,"left":{"leaf":False,"feature":"num_legs","threshold":2.5,"left":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"rabbit"},"right":{"leaf":True,"animal":"rabbit"}},"right":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"horse"},"right":{"leaf":False,"feature":"has_fur","threshold":0.5,"left":{"leaf":True,"animal":"elephant"},"right":{"leaf":True,"animal":"lion"}}}},"right":{"leaf":False,"feature":"num_legs","threshold":0,"left":{"leaf":True,"animal":"dolphin"},"right":{"leaf":True,"animal":"penguin"}}}}},"right":{"leaf":False,"feature":"is_mammal","threshold":0.5,"left":{"leaf":False,"feature":"lays_eggs","threshold":0.5,"left":{"leaf":True,"animal":"butterfly"},"right":{"leaf":False,"feature":"lives_in_water","threshold":0.5,"left":{"leaf":True,"animal":"butterfly"},"right":{"leaf":False,"feature":"is_carnivore","threshold":0.5,"left":{"leaf":True,"animal":"parrot"},"right":{"leaf":True,"animal":"eagle"}}}},"right":{"leaf":True,"animal":"bat"}}}


@st.cache_resource
def load_tree():
    """Try to train from animals.csv; fall back to embedded tree."""
    csv_path = os.path.join(os.path.dirname(__file__), "animals.csv")
    if not os.path.exists(csv_path):
        return FALLBACK_TREE, False

    try:
        import pandas as pd
        from sklearn.tree import DecisionTreeClassifier

        df = pd.read_csv(csv_path)
        feature_cols = [c for c in df.columns if c != "animal"]
        X, y = df[feature_cols], df["animal"]

        clf = DecisionTreeClassifier(max_depth=8, criterion="gini", random_state=42)
        clf.fit(X, y)

        t = clf.tree_
        class_names = list(clf.classes_)

        def _build(nid):
            if t.children_left[nid] == -1:
                return {"leaf": True, "animal": class_names[t.value[nid][0].argmax()]}
            return {
                "leaf": False,
                "feature": feature_cols[t.feature[nid]],
                "threshold": round(float(t.threshold[nid]), 4),
                "left": _build(t.children_left[nid]),
                "right": _build(t.children_right[nid]),
            }

        return _build(0), True
    except Exception as e:
        st.sidebar.warning(f"Could not train from CSV: {e}\nUsing fallback tree.")
        return FALLBACK_TREE, False


# ── Session state init ────────────────────────────────────────────────────────
def reset_game(tree):
    st.session_state.node = tree
    st.session_state.history = []       # list of (question_str, bool)
    st.session_state.q_num = 0
    st.session_state.phase = "question" # question | result
    st.session_state.feedback = None    # None | True | False


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    tree, from_csv = load_tree()

    if "node" not in st.session_state:
        st.session_state.wins = 0
        st.session_state.games = 0
        reset_game(tree)

    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("# 🔍 Animal Detective")
    st.caption(
        f"Trained from **animals.csv** (scikit-learn DecisionTreeClassifier)"
        if from_csv else
        "Using built-in decision tree — place **animals.csv** alongside `app.py` to retrain."
    )

    # ── Animal pill grid ──────────────────────────────────────────────────────
    guessed = (
        st.session_state.node.get("animal")
        if st.session_state.phase == "result" and st.session_state.node.get("leaf")
        else None
    )
    pills_html = '<div class="pill-row">'
    for name, emoji in ANIMALS.items():
        cls = "pill active" if name == guessed else "pill"
        pills_html += f'<span class="{cls}">{emoji} {name}</span>'
    pills_html += "</div>"
    st.markdown(pills_html, unsafe_allow_html=True)

    st.markdown("---")

    # ── QUESTION PHASE ────────────────────────────────────────────────────────
    if st.session_state.phase == "question":
        node = st.session_state.node

        # Leaf reached without user action — auto-advance
        if node.get("leaf"):
            st.session_state.phase = "result"
            st.session_state.games += 1
            st.rerun()

        q_num = st.session_state.q_num + 1
        question = feature_to_question(node["feature"], node["threshold"])

        # Progress
        st.progress(min((q_num - 1) / 8, 1.0))
        st.caption(f"Question {q_num} of ≤ 8")

        st.markdown(f"""
        <div class="question-box">
            <p style="font-size:1.35rem;font-weight:500;margin:0;">{question}</p>
        </div>
        """, unsafe_allow_html=True)

        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✓  Yes", key="btn_yes", type="primary", use_container_width=True):
                st.session_state.history.append((question, True))
                st.session_state.node = node["right"]
                st.session_state.q_num += 1
                if st.session_state.node.get("leaf"):
                    st.session_state.phase = "result"
                    st.session_state.games += 1
                st.rerun()

        with col_no:
            if st.button("✗  No", key="btn_no", use_container_width=True):
                st.session_state.history.append((question, False))
                st.session_state.node = node["left"]
                st.session_state.q_num += 1
                if st.session_state.node.get("leaf"):
                    st.session_state.phase = "result"
                    st.session_state.games += 1
                st.rerun()

        # History so far
        if st.session_state.history:
            st.markdown("**Answers so far:**")
            history_html = ""
            for q, ans in st.session_state.history:
                badge = '<span class="badge badge-yes">Yes</span>' if ans else '<span class="badge badge-no">No</span>'
                history_html += f'<div class="history-item">{badge}<span>{q}</span></div>'
            st.markdown(history_html, unsafe_allow_html=True)

    # ── RESULT PHASE ─────────────────────────────────────────────────────────
    elif st.session_state.phase == "result":
        animal = st.session_state.node["animal"]
        emoji  = ANIMALS.get(animal, "🐾")
        q_num  = st.session_state.q_num

        st.progress(1.0)

        st.markdown(f"""
        <div class="result-card">
            <div class="result-emoji">{emoji}</div>
            <div class="result-name">{animal.upper()}</div>
            <p style="color:#9ca3af;font-size:0.85rem;margin:0.3rem 0 0;">
                I asked {q_num} question{"s" if q_num != 1 else ""}.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Feedback buttons
        if st.session_state.feedback is None:
            st.markdown("**Was I right?**")
            col_c, col_w = st.columns(2)
            with col_c:
                if st.button("✓  Yes!", key="btn_correct", type="primary", use_container_width=True):
                    st.session_state.feedback = True
                    st.session_state.wins += 1
                    st.rerun()
            with col_w:
                if st.button("✗  No…", key="btn_wrong", use_container_width=True):
                    st.session_state.feedback = False
                    st.rerun()
        elif st.session_state.feedback is True:
            st.markdown(f'<div class="win-box">🎉 Got it in {q_num} question{"s" if q_num!=1 else ""}!</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="lose-box">Hmm — add the correct animal to animals.csv and retrain!</div>', unsafe_allow_html=True)

        # History
        if st.session_state.history:
            st.markdown("**My reasoning:**")
            history_html = ""
            for q, ans in st.session_state.history:
                badge = '<span class="badge badge-yes">Yes</span>' if ans else '<span class="badge badge-no">No</span>'
                history_html += f'<div class="history-item">{badge}<span>{q}</span></div>'
            st.markdown(history_html, unsafe_allow_html=True)

        st.markdown("---")
        if st.button("🔄  Play again", use_container_width=True):
            reset_game(tree)
            st.rerun()

    # ── Sidebar stats ─────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### 📊 Stats")
        col1, col2 = st.columns(2)
        col1.metric("Wins",  st.session_state.wins)
        col2.metric("Games", st.session_state.games)

        if st.session_state.games > 0:
            pct = round(st.session_state.wins / st.session_state.games * 100)
            st.progress(pct / 100, text=f"{pct}% accuracy")

        st.markdown("---")
        st.markdown("### 🧠 How it works")
        st.markdown("""
A **DecisionTreeClassifier** from scikit-learn is trained on
`animals.csv`, which encodes 20 animals across 9 binary/numeric features:

| Feature | Type |
|---|---|
| is_carnivore | 0/1 |
| has_wings | 0/1 |
| lays_eggs | 0/1 |
| has_fur | 0/1 |
| has_legs | 0/1 |
| lives_in_water | 0/1 |
| has_tail | 0/1 |
| is_mammal | 0/1 |
| num_legs | integer |

The trained tree is extracted as a nested dict and walked
interactively based on your yes/no answers.
        """)

        if from_csv:
            st.success("✓ Trained from animals.csv")
        else:
            st.info("Using built-in tree.\nDrop `animals.csv` next to `app.py` to enable live training.")


if __name__ == "__main__":
    main()
