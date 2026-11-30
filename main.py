from core.modes.learn_mode import stream_learning_plan
from core.modes.teacher_mode import stream_concept
from core.modes.test_mode import generate_quiz, Quiz

# Change this single line if you switch to a faster model like "qwen3.5:0.8b"
DEFAULT_MODEL = "qwen3.5:2b"


def print_stream(generator) -> str:
    """Prints streamed chunks live and returns the full collected text."""
    full_response = []
    for chunk in generator:
        print(chunk, end="", flush=True)
        full_response.append(chunk)
    print()
    return "".join(full_response)


def run_quiz_session(quiz: Quiz) -> None:
    """Displays MCQs one by one, validates user input, and grades the quiz."""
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


def main() -> None:
    print("==========================================")
    print(f"  Study Assistant AI Agent ({DEFAULT_MODEL})")
    print("==========================================")

    while True:
        print("\nSelect a Study Mode:")
        print("  1. Learn Mode   (Topic overview, roadmap & timeline)")
        print("  2. Teacher Mode (Deep dive into a specific concept)")
        print("  3. Test Mode    (Interactive MCQ quiz)")
        print("  4. Exit")

        choice = input("\nEnter your choice (1-4): ").strip()

        try:
            if choice == "1":
                topic = input("Enter a broad topic to learn: ").strip()
                if not topic:
                    print("Topic cannot be empty.")
                    continue
                print(f"\nGenerating learning plan for '{topic}'...\n")
                print_stream(stream_learning_plan(topic, model_name=DEFAULT_MODEL))

            elif choice == "2":
                concept = input("Enter a specific concept to understand: ").strip()
                if not concept:
                    print("Concept cannot be empty.")
                    continue
                print(f"\nExplaining '{concept}'...\n")
                print_stream(stream_concept(concept, model_name=DEFAULT_MODEL))

            elif choice == "3":
                topic = input("Enter a topic to test yourself on: ").strip()
                if not topic:
                    print("Topic cannot be empty.")
                    continue
                count_str = input("Number of questions (press Enter for 3): ").strip()
                num_q = int(count_str) if count_str.isdigit() and int(count_str) > 0 else 3

                print(f"\nGenerating {num_q} MCQs on '{topic}' (please wait)...")
                quiz = generate_quiz(topic, num_questions=num_q, model_name=DEFAULT_MODEL)
                run_quiz_session(quiz)

            elif choice == "4":
                print("Exiting Study Assistant. Happy studying!")
                break

            else:
                print("Invalid option. Please enter 1, 2, 3, or 4.")

        except KeyboardInterrupt:
            print("\nSession interrupted. Returning to menu...")
        except Exception as e:
            print(f"\n[Error] Could not complete request: {e}")
            print("Make sure Ollama is running in the background and try again.")


if __name__ == "__main__":
    main()