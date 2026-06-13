const MoaformApp = {
  showMessage: function (msg) {
    const toast = document.getElementById("toastMessage");
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.remove("show");
    void toast.offsetWidth;
    toast.classList.add("show");
  },

  // 2. 동적 기능 제어
  questionCount: 1,

  // 주관식/객관식 선택에 따른 옵션 컨테이너 숨김/표시 (ENUM 매칭 적용)
  toggleQuestionType: function (selectEl, optionsContainerId) {
    const container = document.getElementById(optionsContainerId);
    const inputs = container.querySelectorAll("input");

    // DB의 ENUM 값 'MULTIPLE_CHOICE'와 정확히 매칭
    if (selectEl.value === "MULTIPLE_CHOICE") {
      container.classList.remove("hidden");
      inputs.forEach((input) => (input.disabled = false));
    } else {
      container.classList.add("hidden");
      inputs.forEach((input) => (input.disabled = true)); // 주관식이면 옵션 데이터 전송 방지
    }
  },

  // 문항 추가
  addQuestionMock: function () {
    this.questionCount++;
    const qId = "q_" + this.questionCount;
    const optContId = "options_" + this.questionCount;
    const container = document.getElementById("create-questions-container");

    const html = `
      <div class="question-block" id="${qId}">
          <div class="question-header">
              <span class="question-title">문항 ${this.questionCount}</span>
              <button type="button" class="btn-icon" onclick="MoaformApp.removeElement('${qId}')" title="문항 삭제">삭제</button>
          </div>
          <div class="form-group">
              <input type="text" class="form-control" name="q_text[]" placeholder="질문을 입력하세요" required>
          </div>
          <div>
              <select class="form-control" name="q_type[]" onchange="MoaformApp.toggleQuestionType(this, '${optContId}')">
                  <option value="MULTIPLE_CHOICE">객관식 (단일 선택)</option>
                  <option value="SHORT_ANSWER">주관식 (단답형)</option>
              </select>
          </div>
          <div id="${optContId}" class="options-container">
              <div class="option-row">
                  <input type="text" class="form-control" name="q_${this.questionCount}_opts[]" placeholder="옵션 1" required>
              </div>
              <button type="button" class="btn btn-outline" style="padding: 0.4rem 1rem; margin-top: 0.5rem;" onclick="MoaformApp.addOption('${optContId}', ${this.questionCount})">+ 옵션 추가</button>
          </div>
      </div>
    `;
    container.insertAdjacentHTML("beforeend", html);
  },

  // 옵션 추가
  addOption: function (containerId, qNum) {
    const container = document.getElementById(containerId);
    const addBtn = container.querySelector("button.btn-outline");
    const optId = "opt_" + Date.now();
    const html = `<div class="option-row" id="${optId}"><input type="text" class="form-control" name="q_${qNum}_opts[]" placeholder="새 옵션" required><button type="button" class="btn-icon" onclick="this.parentElement.remove()">✖</button></div>`;
    addBtn.insertAdjacentHTML("beforebegin", html);
  },

  // 삭제 후 재정렬 호출
  removeElement: function (elementId) {
    const el = document.getElementById(elementId);
    if (el) {
      el.remove();
      this.reorderQuestions();
    }
  },

  // 문항 번호와 내부 name 속성까지 완벽하게 재정렬 (매우 중요)
  reorderQuestions: function () {
    const blocks = document.querySelectorAll(".question-block");
    this.questionCount = blocks.length; // 현재 남은 문항 수로 카운트 초기화

    blocks.forEach((block, index) => {
      const newNum = index + 1;
      const qId = "q_" + newNum;
      const optContId = "options_" + newNum;

      block.id = qId;
      block.querySelector(".question-title").textContent = "문항 " + newNum;

      // select 박스 재연결
      const select = block.querySelector("select");
      select.onchange = function () {
        MoaformApp.toggleQuestionType(this, optContId);
      };

      // 옵션 컨테이너 id 변경
      const optCont = block.querySelector(".options-container");
      optCont.id = optContId;

      // 옵션 input의 name 속성을 newNum으로 업데이트하여 서버가 인식하게 함
      optCont.querySelectorAll("input").forEach((input) => {
        input.name = `q_${newNum}_opts[]`;
      });

      // 옵션 추가 버튼 재연결
      optCont.querySelector("button").onclick = () =>
        MoaformApp.addOption(optContId, newNum);
    });
  },
};
