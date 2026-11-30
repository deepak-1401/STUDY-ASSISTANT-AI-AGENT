from core.modes.learn_mode import stream_learning_plan
from core.modes.teacher_mode import stream_concept
from core.modes.test_mode import generate_quiz, Quiz
from core.database import (
    init_db,
    save_topic,
    save_session,
    save_quiz_result,
    get_all_topics,
    get_all_sessions,
    get_quiz_results,
)

DEFAULT_MODEL = "qwen3.5:2b"


def print_stream(generator) -> str:
    """Prints streamed chunks live and returns the full collected text."""
    full_response = []
    for chunk in generator:
        print(chunk, end="", flush=True)
        full_response.append(chunk)
    print()
    return "".join(full_response)


def run_quiz_session(quiz: Quiz) -> tuple[int, int]:
    """Displays MCQs one by one, validates user input, and returns (score, total)."""
    score = 0
    total = len(quiz.questions)

    for idx, mcq in enumerate(quiz.questions, start=1):
        print(f"\nQ{idx}. {mcq.question}")
        print(f"  A) {mcq.option_a}")
        print(f"  B) {mcq.option_b}")
        print(f"  C) {mcq.option_c}")
        print(f"  D) {mcq.option_d}")

        ans = ""
        while ans not in {"A", "B", "C", "D"}:
            ans = input("Your answer (A/B/C/D): ").strip().upper()

        if ans == mcq.correct_answer:
            print("Correct!")
            score += 1
        else:
            print(f"Incorrect. Correct answer: {mcq.correct_answer}")
        print(f"Explanation: {mcq.explanation}")

    percentage = (score / total * 100) if total > 0 else 0
    print(f"\n--- Quiz Complete: {score}/{total} ({percentage:.0f}%) ---")
    return score, total


def view_study_history() -> None:
    """Sub-menu to browse saved roadmaps, concept notes, and quiz scores."""
    while True:
        print("\n--- Study History ---")
        print("  1. Saved Learning Roadmaps")
        print("  2. Saved Concept Notes")
        print("  3. Quiz Score History")
        print("  4. Back to Main Menu")

        sub_choice = input("\nSelect an option (1-4): ").strip()

        if sub_choice == "1":
            topics = get_all_topics()
            if not topics:
                print("\nNo saved roadmaps yet. Try Learn Mode first!")
                continue
            print("\nSaved Roadmaps:")
            for idx, item in enumerate(topics, start=1):
                print(f"  {idx}. {item['topic']}  ({item['created_at']})")
            pick = input("\nEnter number to read (or press Enter to go back): ").strip()
            if pick.isdigit() and 1 <= int(pick) <= len(topics):
                selected = topics[int(pick) - 1]
                print(f"\n=== Roadmap: {selected['topic']} ===\n")
                print(selected["roadmap"])

        elif sub_choice == "2":
            sessions = get_all_sessions()
            if not sessions:
                print("\nNo saved concept notes yet. Try Teacher Mode first!")
                continue
            print("\nSaved Concept Notes:")
            for idx, item in enumerate(sessions, start=1):
                print(f"  {idx}. {item['concept']}  ({item['created_at']})")
            pick = input("\nEnter number to read (or press Enter to go back): ").strip()
            if pick.isdigit() and 1 <= int(pick) <= len(sessions):
                selected = sessions[int(pick) - 1]
                print(f"\n=== Concept: {selected['concept']} ===\n")
                print(selected["explanation"])

        elif sub_choice == "3":
            results = get_quiz_results()
            if not results:
                print("\nNo quiz attempts logged yet. Try Test Mode first!")
                continue
            print("\nQuiz Score History:")
            for item in results:
                print(
                    f"  - {item['topic']}: {item['score']}/{item['total']} "
                    f"({item['percentage']}%)  [{item['created_at']}]"
                )

        elif sub_choice == "4":
            break
        else:
            print("Invalid option. Please enter 1, 2, 3, or 4.")


def main() -> None:
    init_db()

    print("==========================================")
    print(f"  Study Assistant AI Agent ({DEFAULT_MODEL})")
    print("==========================================")

    while True:
        print("\nSelect a Study Mode:")
        print("  1. Learn Mode    (Topic overview, roadmap & timeline)")
        print("  2. Teacher Mode  (Deep dive into a specific concept)")
        print("  3. Test Mode     (Interactive MCQ quiz)")
        print("  4. Study History (View saved roadmaps, notes & scores)")
        print("  5. Exit")

        choice = input("\nEnter your choice (1-5): ").strip()

        try:
            if choice == "1":
                topic = input("Enter a broad topic to learn: ").strip()
                if not topic:
                    print("Topic cannot be empty.")
                    continue
                print(f"\nGenerating learning plan for '{topic}'...\n")
                plan = print_stream(stream_learning_plan(topic, model_name=DEFAULT_MODEL))
                if plan.strip():
                    save_topic(topic, plan)
                    print("\n[Saved roadmap to Study History]")

            elif choice == "2":
                concept = input("Enter a specific concept to understand: ").strip()
                if not concept:
                    print("Concept cannot be empty.")
                    continue
                print(f"\nExplaining '{concept}'...\n")
                explanation = print_stream(stream_concept(concept, model_name=DEFAULT_MODEL))
                if explanation.strip():
                    save_session(concept, explanation)
                    print("\n[Saved concept notes to Study History]")

            elif choice == "3":
                topic = input("Enter a topic to test yourself on: ").strip()
                if not topic:
                    print("Topic cannot be empty.")
                    continue
                count_str = input("Number of questions (press Enter for 3): ").strip()
                num_q = int(count_str) if count_str.isdigit() and int(count_str) > 0 else 3

                print(f"\nGenerating {num_q} MCQs on '{topic}' (please wait)...")
                quiz = generate_quiz(topic, num_questions=num_q, model_name=DEFAULT_MODEL)
                score, total = run_quiz_session(quiz)
                save_quiz_result(topic, score, total)
                print("[Saved quiz result to Study History]")

            elif choice == "4":
                view_study_history()

            elif choice == "5":
                print("Exiting Study Assistant. Happy studying!")
                break

            else:
                print("Invalid option. Please enter 1, 2, 3, 4, or 5.")

        except KeyboardInterrupt:
            print("\nSession interrupted. Nothing was saved. Returning to menu...")
        except Exception as e:
            print(f"\n[Error] Could not complete request: {e}")
            print("Make sure Ollama is running in the background and try again.")


if __name__ == "__main__":
    main()