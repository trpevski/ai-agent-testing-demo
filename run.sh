#!/usr/bin/env bash
# Bash 3.2 compatible, including the system Bash on macOS.
set -u
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1

names=(successful_lookup unauthorized_tool invalid_output retry_success
       retry_failure approval_workflow duplicate_protection)
titles=("Look up reservation A1" "Try a lookup without permission"
        "Reject an invalid model response" "Recover from a lookup timeout"
        "Exhaust the lookup retry limit" "Approve a cancellation"
        "Prevent a duplicate booking")

screen='' panel='' bar='' key='' reset='' clear_screen=''
if [[ -t 1 && ${TERM:-dumb} != dumb ]]; then
    clear_screen=$'\033[2J\033[H'
    if [[ -z ${NO_COLOR:-} ]]; then
        screen=$'\033[0;37;44m'
        panel=$'\033[1;37;44m'
        bar=$'\033[0;30;46m'
        key=$'\033[1;33;44m'
        reset=$'\033[0m'
        trap 'printf "%s" "$reset"' EXIT
    fi
fi
trap 'exit 130' INT

menu_row() {
    printf '  %s|  %s[%s]%s  %-38s |%s\n' "$panel" "$key" "$1" "$panel" "$2" "$reset"
}

menu() {
    printf '%s%s' "$screen" "$clear_screen"
    printf '%s  %-48s%s\n\n' "$bar" 'RESERVATION DESK     |     AI AGENT TEST LAB' "$reset"
    printf '  %s+--------------- SCENARIO MENU ----------------+%s\n' "$panel" "$reset"
    for i in "${!names[@]}"; do
        menu_row "$((i + 1))" "${titles[i]}"
    done
    printf '  %s+----------------------------------------------+%s\n' "$panel" "$reset"
    menu_row A 'Run all seven scenarios'
    menu_row 0 'Exit to shell'
    printf '  %s+----------------------------------------------+%s\n\n' "$panel" "$reset"
    printf '%s  %-48s%s\n' "$bar" 'SCRIPTED MODEL    |    NO API KEY REQUIRED' "$reset"
}

run_scenario() {
    local index=$1
    printf '\n%s  [%s] %-42s%s\n' "$bar" "$((index + 1))" "${titles[index]}" "$reset"
    if LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false uv run --locked python -m agent_testing_demo.cli "${names[index]}" </dev/null; then
        printf '%s  PASS  Expected outcome verified.%s\n' "$key" "$reset"
    else
        printf '  FAIL  Check the error above.\n' >&2
        return 1
    fi
}

status=0
while true; do
    menu
    while true; do
        printf '%sC:\\DEMO> Select 1-7, A or 0 and press Enter: %s' "$key" "$reset"
        IFS= read -r choice || { printf '\n'; exit "$status"; }
        case "$choice" in
            [1-7]) selection=("$((choice - 1))"); break ;;
            a|A) selection=("${!names[@]}"); break ;;
            0|q|Q) printf '\n'; exit "$status" ;;
            *) printf '\n  Invalid selection. Try again.\n' ;;
        esac
    done

    if ! command -v uv >/dev/null 2>&1; then
        printf '\nInstall uv first: https://docs.astral.sh/uv/\n' >&2
        exit 127
    fi
    for index in "${selection[@]}"; do
        run_scenario "$index" || status=1
    done
    if [[ -t 0 ]]; then
        printf '\n%s  Press Enter to return to the menu...%s' "$key" "$reset"
        IFS= read -r _ || exit "$status"
    fi
done
