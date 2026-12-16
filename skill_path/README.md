# Skill Path

Industry-neutral skill tree for Odoo 19. It depends on `hr_skills` and `mail`.

The catalog is shared. Each person has their own level, dates, proof bar and rewards.

- A skill exists once. Department lines say where it counts, with a weight and a minimum.
- The profile group uses the person's department and company-wide lines. A skill that belongs only to another department does not move the group.
- A branch stays closed until its gate skill has been confirmed. A later drop does not close it.
- The person requests a level. The direct manager or HR confirms it. Nobody confirms their own request.
- One quarter of the bar per new proof. The fourth quarter starts the next level.
- A notified department line tells HR and that department's manager once per crossing.
- Recognition is told to the person at once. A reward with a value stays a proposal until HR grants it.
