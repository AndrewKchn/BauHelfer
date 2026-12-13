// The place search fields (#41, docs/specs/job-places.md R15; #42, docs/specs/job-map.md R24,
// D18): in the job form and in the job list filter. Each field is a [data-place-search]
// block (templates/jobs/_place_search.html) naming the plain list it replaces. The script
// shows the search field instead of the list, and writes a tapped suggestion back into the
// list, which the form sends. Without JavaScript the plain list stays.
document.querySelectorAll("[data-place-search]").forEach((search) => {
  const select = document.getElementById(search.dataset.placeSearch);
  const input = search.querySelector("input");
  const list = search.querySelector("[data-suggestions]");
  select.closest("label").classList.add("hidden");
  search.classList.remove("hidden");
  document.querySelector(`label[for="${select.id}"]`).htmlFor = input.id;
  const choose = (button) => {
    select.value = button.dataset.place;
    input.value = button.dataset.label;
    list.replaceChildren();
    select.dispatchEvent(new Event("input", { bubbles: true }));  // the job form's "unsaved changes"
  };
  list.addEventListener("click", (event) => {
    const button = event.target.closest("[data-place]");
    if (button) choose(button);
  });
  // Typed but not chosen: no silent old place. The job form then asks for one; the filter
  // shows all locations.
  input.addEventListener("input", () => { select.value = ""; });
  input.addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();  // Enter chooses the first suggestion, it does not send
    const first = list.querySelector("[data-place]");
    if (first) choose(first);
  });
  // The typed text is not a filter or a field of the job: only the list's value is sent,
  // so the filter's address gets no "q=".
  select.form.addEventListener("formdata", (event) => event.formData.delete(input.name));
});
