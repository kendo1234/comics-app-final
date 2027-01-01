/* Add page: focus the first field, and manage the rows on the Several tab. */
(function () {
  document.querySelector("#addForm .input").focus();
  const rows = document.getElementById("rows");
  if (!rows) return;

  // The server reads title_0, title_1… so names follow the order on screen
  const renumber = () => [...rows.children].forEach((row, i) => {
    row.querySelector("legend").textContent = `Comic ${i + 1}`;
    row.querySelectorAll("input").forEach((input) => { input.name = input.name.replace(/\d+$/, i); });
  });

  document.getElementById("anotherRow").addEventListener("click", () => {
    const row = rows.lastElementChild.cloneNode(true);
    const volume = row.querySelector('[name^="volume_"]:not([name^="volume_title"])');
    row.querySelector('[name^="volume_title"]').value = "";
    volume.value = /^\d+$/.test(volume.value.trim()) ? Number(volume.value) + 1 : "";
    rows.append(row);
    renumber();
    volume.focus();
    volume.select();
  });

  rows.addEventListener("click", (event) => {
    if (!event.target.matches("[data-remove]") || rows.children.length < 2) return;
    event.target.closest(".comic-row").remove();
    renumber();
    rows.lastElementChild.querySelector("input").focus();
  });
})();
