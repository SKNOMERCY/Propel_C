// Explore alternatives without changing the saved target or completion controls.
export function renderComparison(container, plan, sample, budget, objective) {
  container.replaceChildren();
  const options = plan.alternatives;
  if (!options?.length || !plan.minimum_hours) return;

  const heading = document.createElement('h4');
  heading.textContent = options.length > 1 ? 'Compare study plans' : 'Time breakdown';
  const note = document.createElement('p');
  note.className = 'twin-help';
  note.textContent = `Each estimate includes ${plan.validation_hours * 60} minutes for skill checks.`;
  container.append(heading, note);

  for (const option of options) {
    const row = document.createElement('div');
    row.className = 'plan-choice';
    const selected = plan.total_hours === option.total_hours;
    const info = document.createElement('div');
    const title = document.createElement('strong');
    const time = option.total_hours;
    const count = option.learning_count;
    title.textContent = `${time} h · ${count} learning ${count === 1 ? 'activity' : 'activities'}`;
    const list = document.createElement('p');
    list.textContent = option.activities.join(' · ') || 'Skill checks only';
    info.append(title, list);
    row.append(info);

    const state = document.createElement('span');
    state.textContent = selected ? 'Current plan' : option.fits_budget ? 'Within budget' : 'Over budget';
    if (selected) row.classList.add('is-current');
    row.append(state);

    if (!selected && !sample) {
      const use = document.createElement('button');
      use.type = 'button';
      use.className = 'btn btn-quiet';
      use.textContent = `Use ${time} h in form`;
      use.onclick = () => {
        // At this budget every plan with fewer actions takes too long.
        objective.value = 'actions';
        budget.value = String(time);
        budget.focus();
        budget.scrollIntoView({block: 'center'});
      };
      row.append(use);
    }
    container.append(row);
  }
  if (!sample && (options.length > 1 || !plan.feasible)) {
    const hint = document.createElement('p');
    hint.className = 'twin-help';
    hint.textContent = 'Choosing a time fills in the budget and selects fewest learning actions. Review and save the target to recalculate.';
    container.append(hint);
  }
}
