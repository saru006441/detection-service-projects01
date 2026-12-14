import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api.js";

function moduleStatusLabel(status) {
  const labels = {
    locked: "Locked",
    in_progress: "In progress",
    quiz_available: "Quiz available",
    needs_improvement: "Needs improvement",
    passed: "Passed",
    completed: "Completed",
  };
  return labels[status] || "In progress";
}

function validPendingQuiz(pending) {
  return Boolean(
    pending &&
      typeof pending === "object" &&
      typeof pending.moduleId === "string" &&
      pending.attempt &&
      typeof pending.attempt.attemptId === "string" &&
      Array.isArray(pending.attempt.questions) &&
      pending.attempt.questions.length === 10 &&
      pending.answers &&
      typeof pending.answers === "object" &&
      !Array.isArray(pending.answers),
  );
}

function formatAttemptDate(value) {
  if (!value) return "Date unavailable";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

function AwarenessAcademy({ user }) {
  const [course, setCourse] = useState(null);
  const [progress, setProgress] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [view, setView] = useState("dashboard");
  const [activeModule, setActiveModule] = useState(null);
  const [lessonIndex, setLessonIndex] = useState(0);
  const [quizAttempt, setQuizAttempt] = useState(null);
  const [answers, setAnswers] = useState({});
  const [questionIndex, setQuestionIndex] = useState(0);
  const [quizResult, setQuizResult] = useState(null);
  const [pendingQuizRestore, setPendingQuizRestore] = useState(null);
  const pendingQuizStorageKey = `scamsense:pending-course-quiz:${user.uid}`;

  const loadCourse = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const token = await user.getIdToken();
      const [courseData, progressData, historyData] = await Promise.all([
        api.getAwarenessCourse(),
        api.getAwarenessProgress(token),
        api.getAwarenessQuizHistory(token),
      ]);
      setCourse(courseData);
      setProgress(progressData);
      setHistory(historyData.attempts || []);
    } catch (loadError) {
      setError(loadError.message || "The learning course could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    loadCourse();
  }, [loadCourse]);

  const moduleStates = useMemo(
    () => new Map((progress?.modules || []).map((item) => [item.id, item])),
    [progress],
  );

  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(pendingQuizStorageKey);
      if (!saved) return;
      const pending = JSON.parse(saved);
      if (validPendingQuiz(pending)) {
        setPendingQuizRestore(pending);
      } else {
        sessionStorage.removeItem(pendingQuizStorageKey);
      }
    } catch {
      setActionError(
        "A pending quiz could not be restored from this browser. Keep this tab open and retry the save.",
      );
    }
  }, [pendingQuizStorageKey]);

  useEffect(() => {
    if (!course || !pendingQuizRestore) return;
    const moduleSummary = course.modules.find(
      (item) => item.id === pendingQuizRestore.moduleId,
    );
    if (!moduleSummary) {
      setActionError("The saved quiz belongs to a course module that is unavailable.");
      return;
    }
    const savedAnswers = pendingQuizRestore.answers;
    const firstUnanswered = pendingQuizRestore.attempt.questions.findIndex(
      (question) => !Object.prototype.hasOwnProperty.call(savedAnswers, question.id),
    );
    setActiveModule({ ...moduleSummary, lessons: [] });
    setQuizAttempt(pendingQuizRestore.attempt);
    setAnswers(savedAnswers);
    setQuestionIndex(
      firstUnanswered < 0
        ? pendingQuizRestore.attempt.questions.length - 1
        : firstUnanswered,
    );
    setView("quiz");
    setActionError("Your unsaved quiz was restored. Submit it again to save the result.");
    setPendingQuizRestore(null);
  }, [course, pendingQuizRestore]);

  useEffect(() => {
    if (!quizAttempt || !activeModule) return;
    try {
      sessionStorage.setItem(
        pendingQuizStorageKey,
        JSON.stringify({
          moduleId: activeModule.id,
          attempt: quizAttempt,
          answers,
          questionIndex,
        }),
      );
    } catch {
      setActionError(
        "This browser could not preserve the pending quiz locally. Keep this tab open and retry the save.",
      );
    }
  }, [
    activeModule,
    answers,
    pendingQuizStorageKey,
    questionIndex,
    quizAttempt,
  ]);

  async function runAction(action) {
    setBusy(true);
    setActionError("");
    try {
      return await action(await user.getIdToken());
    } catch (actionFailure) {
      setActionError(actionFailure.message || "That course action could not be completed. Retry it.");
      return null;
    } finally {
      setBusy(false);
    }
  }

  async function openModule(moduleSummary) {
    if (quizAttempt) {
      setView("quiz");
      setActionError("Save the pending quiz before opening another module.");
      return;
    }
    if (!moduleStates.get(moduleSummary.id)?.unlocked || busy) return;
    const detail = await runAction((token) =>
      api.getAwarenessModule(moduleSummary.id, token),
    );
    if (!detail) return;
    const moduleProgress = moduleStates.get(moduleSummary.id);
    const nextLessonIndex = moduleProgress?.learningCompleted
      ? 0
      : moduleProgress
      ? Math.min(moduleProgress.completedLessonCount, detail.lessons.length - 1)
      : 0;
    setActiveModule(detail);
    setLessonIndex(nextLessonIndex);
    setQuizAttempt(null);
    setQuizResult(null);
    setView("lesson");
    setActionError("");
  }

  async function markLessonComplete() {
    if (!activeModule || !activeLesson || busy) return;
    const nextProgress = await runAction((token) =>
      api.completeAwarenessLesson(activeModule.id, activeLesson.id, token),
    );
    if (!nextProgress) return;
    setProgress(nextProgress);
    if (lessonIndex < activeModule.lessons.length - 1) {
      setLessonIndex((index) => index + 1);
    }
  }

  async function markModuleComplete() {
    if (!activeModule || busy) return;
    const nextProgress = await runAction((token) =>
      api.completeAwarenessModule(activeModule.id, token),
    );
    if (!nextProgress) return;
    setProgress(nextProgress);
    setView(activeModule.quiz ? "quiz-ready" : "module-complete");
  }

  async function startQuiz() {
    if (!activeModule || busy) return;
    if (quizAttempt) {
      setView("quiz");
      return;
    }
    const attempt = await runAction((token) =>
      api.startAwarenessQuiz(activeModule.id, token),
    );
    if (!attempt) return;
    setQuizAttempt(attempt);
    setAnswers({});
    setQuestionIndex(0);
    setQuizResult(null);
    setView("quiz");
  }

  async function submitQuiz() {
    if (!activeModule || !quizAttempt || busy) return;
    const result = await runAction((token) =>
      api.submitAwarenessQuiz(
        activeModule.id,
        quizAttempt.attemptId,
        answers,
        token,
      ),
    );
    if (!result) return;
    try {
      sessionStorage.removeItem(pendingQuizStorageKey);
    } catch {
      setActionError("The quiz was saved, but this browser could not clear its local retry copy.");
    }
    setQuizResult(result);
    setProgress(result.progress);
    setHistory((previous) => [
      result,
      ...previous.filter((item) => item.attemptId !== result.attemptId),
    ]);
    setQuizAttempt(null);
    setAnswers({});
    setView("result");
  }

  function openQuizHistory(attempt) {
    const moduleSummary = course.modules.find(
      (item) => item.id === attempt.moduleId,
    );
    setActiveModule(moduleSummary ? { ...moduleSummary, lessons: [] } : null);
    setQuizResult(attempt);
    setView("result");
    setActionError("");
  }

  const activeLesson = activeModule?.lessons?.[lessonIndex] || null;
  const completedLessonCount =
    moduleStates.get(activeModule?.id)?.completedLessonCount || 0;
  const allLessonsComplete =
    Boolean(activeModule) &&
    completedLessonCount === activeModule.lessons.length;
  const currentQuestion = quizAttempt?.questions?.[questionIndex] || null;

  if (loading) {
    return <section className="page-section"><div className="academy-state workspace-card" role="status">Loading your ScamSense course…</div></section>;
  }

  if (error) {
    return (
      <section className="page-section">
        <div className="academy-state workspace-card" role="alert">
          <h2>Course unavailable</h2>
          <p>{error}</p>
          <button className="primary-button" type="button" onClick={loadCourse}>Retry</button>
        </div>
      </section>
    );
  }

  if (view === "dashboard") {
    const finished = progress.certificateEligible;
    return (
      <section className="page-section awareness-academy">
        <div className="academy-heading">
          <div>
            <span className="section-eyebrow">SCAMSENSE LEARNING ACADEMY</span>
            <h1>{course.title}</h1>
            <p>{course.introduction}</p>
          </div>
          <button className="text-button" type="button" onClick={loadCourse} disabled={loading}>
            Refresh progress
          </button>
        </div>

        <div className="academy-overview">
          <article className="academy-progress-card">
            <div className="academy-progress-top">
              <div><span className="section-eyebrow">YOUR COURSE PROGRESS</span><strong>{progress.progressPercent}%</strong></div>
              <span>{progress.completedModuleCount} of {course.modules.length} modules</span>
            </div>
            <div className="academy-progress-track" role="progressbar" aria-label="Course progress" aria-valuenow={progress.progressPercent} aria-valuemin="0" aria-valuemax="100">
              <span style={{ width: `${progress.progressPercent}%` }} />
            </div>
            <div className="academy-stats">
              <div><strong>{progress.completedModuleCount}</strong><span>Completed</span></div>
              <div><strong>{progress.remainingModules}</strong><span>Remaining</span></div>
              <div><strong>{progress.knowledgePoints}</strong><span>Knowledge points</span></div>
              <div><strong>{progress.overallQuizPerformance}%</strong><span>Quiz average</span></div>
            </div>
          </article>
          <aside className="academy-next-card">
            <span className="section-eyebrow">{finished ? "COURSE COMPLETE" : "YOUR NEXT STEP"}</span>
            <h2>{finished ? "Knowledge Acquired!" : course.modules.find((item) => item.id === progress.currentModule)?.title || "Continue learning"}</h2>
            <p>{finished ? "You passed every required quiz. Your completion badge is ready." : "Complete the lessons in order. Passing a module quiz unlocks the next topic."}</p>
            {finished ? (
              <div className="academy-certificate"><strong>ScamSense Cyber Awareness</strong><span>Knowledge Acquired</span><small>Completed {progress.completionDate ? new Date(progress.completionDate).toLocaleDateString() : "today"}</small></div>
            ) : (
              <button className="primary-button" type="button" onClick={() => {
                const next = course.modules.find((item) => item.id === progress.currentModule);
                if (next) openModule(next);
              }}>Continue course <span aria-hidden="true">→</span></button>
            )}
          </aside>
        </div>

        <section className="academy-history" aria-labelledby="academy-history-title">
          <div className="academy-module-heading">
            <div>
              <span className="section-eyebrow">YOUR SAVED ATTEMPTS</span>
              <h2 id="academy-history-title">Quiz History</h2>
            </div>
            <span>{history.length} attempt{history.length === 1 ? "" : "s"}</span>
          </div>
          {history.length === 0 ? (
            <p className="academy-history-empty">Submitted quiz results will appear here.</p>
          ) : (
            <div className="academy-history-list">
              {history.map((attempt) => (
                <article className="academy-history-item" key={attempt.attemptId}>
                  <div>
                    <strong>{attempt.moduleName}</strong>
                    <span>Attempt {attempt.attemptNumber || "—"} · {formatAttemptDate(attempt.submittedAt)}</span>
                  </div>
                  <div className="academy-history-score">
                    <strong>{attempt.correctCount}/{attempt.questionCount} · {attempt.percentage}%</strong>
                    <span className={attempt.passed ? "passed" : "failed"}>
                      {attempt.passed ? "Passed" : "Failed"}
                    </span>
                  </div>
                  <button
                    className="secondary-button"
                    type="button"
                    onClick={() => openQuizHistory(attempt)}
                  >
                    View result
                  </button>
                </article>
              ))}
            </div>
          )}
        </section>

        <div className="academy-module-heading">
          <div><span className="section-eyebrow">COURSE CONTENT</span><h2>Modules and assessments</h2></div>
          <span>Complete lessons before each quiz</span>
        </div>
        {actionError && <div className="academy-error" role="alert">{actionError}</div>}
        <div className="academy-module-list">
          {course.modules.map((item) => {
            const state = moduleStates.get(item.id);
            return (
              <article className={`academy-module-card status-${state?.status || "locked"}`} key={item.id}>
                <div className="academy-module-number">{String(item.number).padStart(2, "0")}</div>
                <div className="academy-module-info">
                  <div className="academy-module-title-line"><h3>{item.title}</h3><span className={`academy-status status-${state?.status || "locked"}`}>{moduleStatusLabel(state?.status)}</span></div>
                  <p>{item.description}</p>
                  <div className="academy-module-meta">
                    <span>{item.lessonCount} lessons</span><span>{item.estimatedMinutes} min</span>
                    <span>{item.quiz ? "10-question quiz" : "Course introduction"}</span>
                    {state?.bestScore !== null && state?.bestScore !== undefined && <span>Best: {state.bestScore}%</span>}
                    {state?.attempts > 0 && <span>{state.attempts} attempt{state.attempts === 1 ? "" : "s"}</span>}
                  </div>
                  <div className="academy-module-progress">
                    <span>{state?.completedLessonCount || 0}/{item.lessonCount} lessons complete</span>
                    <div><span style={{ width: `${item.lessonCount ? ((state?.completedLessonCount || 0) / item.lessonCount) * 100 : 0}%` }} /></div>
                  </div>
                </div>
                <button className="secondary-button academy-open-button" type="button" disabled={!state?.unlocked || busy} onClick={() => openModule(item)}>
                  {state?.unlocked ? (state?.learningCompleted ? "Review module" : "Open module") : "Locked"}
                </button>
              </article>
            );
          })}
        </div>
      </section>
    );
  }

  if (view === "quiz" && currentQuestion) {
    const chosen = answers[currentQuestion.id] || "";
    return (
      <section className="page-section awareness-academy">
        <button className="text-button academy-back" type="button" onClick={() => setView("lesson")}>← Back to lessons</button>
        <div className="academy-quiz-shell workspace-card">
          <div className="academy-quiz-heading">
            <span className="section-eyebrow">MODULE {String(activeModule.number).padStart(2, "0")} ASSESSMENT</span>
            <h1>{activeModule.title}</h1>
            <p>Choose the safest answer. You need more than 80% to pass.</p>
          </div>
          <div className="academy-question-progress">
            <span>Question {questionIndex + 1} of {quizAttempt.questionCount}</span>
            <div><span style={{ width: `${((questionIndex + 1) / quizAttempt.questionCount) * 100}%` }} /></div>
          </div>
          <fieldset className="academy-question">
            <legend>{currentQuestion.prompt}</legend>
            {currentQuestion.options.map((option, index) => (
              <label className={`academy-option${chosen === option.id ? " selected" : ""}`} key={option.id}>
                <input type="radio" name={currentQuestion.id} value={option.id} checked={chosen === option.id} onChange={() => setAnswers((value) => ({ ...value, [currentQuestion.id]: option.id }))} />
                <span className="academy-option-letter">{String.fromCharCode(65 + index)}</span>
                <span>{option.text}</span>
              </label>
            ))}
          </fieldset>
          <div className="academy-quiz-actions">
            <button type="button" className="text-button" disabled={questionIndex === 0} onClick={() => setQuestionIndex((index) => index - 1)}>Previous</button>
            {questionIndex < quizAttempt.questions.length - 1 ? (
              <button className="primary-button" type="button" disabled={!chosen} onClick={() => setQuestionIndex((index) => index + 1)}>Next question <span aria-hidden="true">→</span></button>
            ) : (
              <button className="primary-button" type="button" disabled={!chosen || Object.keys(answers).length !== quizAttempt.questions.length || busy} onClick={submitQuiz}>{busy ? "Submitting…" : "Submit quiz"}</button>
            )}
          </div>
          {actionError && <div className="academy-error" role="alert">{actionError}</div>}
          {actionError && (
            <button
              className="secondary-button"
              type="button"
              disabled={busy}
              onClick={submitQuiz}
            >
              {busy ? "Retrying save…" : "Retry Save"}
            </button>
          )}
        </div>
      </section>
    );
  }

  if (!activeModule) {
    return <section className="page-section"><div className="academy-state workspace-card" role="alert"><p>The selected course view is unavailable.</p><button className="secondary-button" type="button" onClick={() => setView("dashboard")}>Return to course</button></div></section>;
  }

  if (view === "quiz-ready") {
    const state = moduleStates.get(activeModule.id);
    return (
      <section className="page-section awareness-academy">
        <button className="text-button academy-back" type="button" onClick={() => setView("lesson")}>← Back to lessons</button>
        <div className="academy-ready-card workspace-card">
          <span className="section-eyebrow">LEARNING MATERIAL COMPLETE</span>
          <h1>{activeModule.title}</h1>
          <p>{state?.passed ? "You have already passed this module. Retake the quiz for more practice, or continue to the next unlocked module." : "Your quiz contains 10 randomly selected questions. Score more than 80% to pass and unlock the next module."}</p>
          <div className="academy-ready-summary"><span>{activeModule.lessons.length} lessons completed</span><span>{state?.attempts || 0} previous attempts</span>{state?.bestScore !== null && state?.bestScore !== undefined && <span>Best score: {state.bestScore}%</span>}</div>
          {actionError && <div className="academy-error" role="alert">{actionError}</div>}
          {state?.learningCompleted ? <button className="primary-button" type="button" disabled={busy} onClick={startQuiz}>{busy ? "Preparing quiz…" : state.passed ? "Retake quiz" : "Start quiz"} <span aria-hidden="true">→</span></button> : <div className="academy-error" role="alert">Complete and mark every lesson before starting the quiz.</div>}
        </div>
      </section>
    );
  }

  if (view === "module-complete") {
    return (
      <section className="page-section awareness-academy">
        <div className="academy-ready-card workspace-card">
          <span className="section-eyebrow">INTRODUCTION COMPLETE</span>
          <h1>{activeModule.title}</h1>
          <p>The introduction is complete. The first scam-specific module is now unlocked.</p>
          <button className="primary-button" type="button" onClick={() => setView("dashboard")}>View unlocked modules <span aria-hidden="true">→</span></button>
        </div>
      </section>
    );
  }

  if (view === "result" && quizResult) {
    const canReviewModule = Boolean(activeModule?.lessons?.length);
    const nextModule = course.modules.find(
      (item) => item.id === progress.currentModule,
    );
    return (
      <section className="page-section awareness-academy">
        <div className={`academy-result-card workspace-card${quizResult.passed ? " passed" : ""}`}>
          <span className="section-eyebrow">{quizResult.passed ? "QUIZ PASSED" : "QUIZ FAILED"}</span>
          <h1>{quizResult.message}</h1>
          <div className="academy-score">{quizResult.percentage ?? quizResult.score}<span>%</span></div>
          <p>{quizResult.moduleName} · Attempt {quizResult.attemptNumber || "—"}</p>
          <div className="academy-result-summary">
            <div><span>Score</span><strong>{quizResult.correctCount} / {quizResult.questionCount}</strong></div>
            <div><span>Correct</span><strong>{quizResult.correctCount}</strong></div>
            <div><span>Incorrect</span><strong>{quizResult.incorrectCount ?? (quizResult.questionCount - quizResult.correctCount)}</strong></div>
            <div><span>Result</span><strong className={quizResult.passed ? "passed" : "failed"}>{quizResult.passed ? "Passed" : "Failed"}</strong></div>
            <div><span>Submitted</span><strong>{formatAttemptDate(quizResult.submittedAt)}</strong></div>
            <div><span>Time taken</span><strong>{quizResult.timeTakenSeconds == null ? "—" : `${quizResult.timeTakenSeconds}s`}</strong></div>
          </div>
          <p>{quizResult.passed ? "The next module is now unlocked." : "You need more than 80% to pass. Review the explanations and try another question set."}</p>
          {progress.certificateEligible && <div className="academy-certificate academy-certificate-large"><strong>ScamSense Cyber Awareness</strong><span>Knowledge Acquired</span><small>Course completed {progress.completionDate ? new Date(progress.completionDate).toLocaleDateString() : "today"}</small></div>}
        </div>
        <div className="academy-review-list">
          <h2>Answer review</h2>
          {quizResult.review.map((item, index) => (
            <article className={`academy-review-item${item.correct ? " correct" : " incorrect"}`} key={item.questionId}>
              <span className="section-eyebrow">QUESTION {index + 1} · {item.correct ? "CORRECT" : "REVIEW"}</span>
              <h3>{item.prompt}</h3>
              {Array.isArray(item.options) ? (
                <div className="academy-review-options">
                  {item.options.map((option) => (
                    <div
                      className={`academy-review-option${option.correct ? " correct" : option.selected ? " incorrect" : ""}`}
                      key={option.id}
                    >
                      <span>{option.text}</span>
                      <span>
                        {option.selected ? "Your answer" : ""}
                        {option.selected && option.correct ? " · " : ""}
                        {option.correct ? "Correct answer" : ""}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <>
                  {!item.correct && <p><strong>Your answer:</strong> {item.selectedAnswer}</p>}
                  <p><strong>Correct answer:</strong> {item.correctAnswer}</p>
                </>
              )}
              <p>{item.explanation}</p>
            </article>
          ))}
        </div>
        <div className="academy-footer-actions">
          <button className="secondary-button" type="button" onClick={() => setView("dashboard")}>Course dashboard</button>
          <button
            className="primary-button"
            type="button"
            onClick={() => {
              if (quizResult.passed && nextModule && nextModule.id !== quizResult.moduleId) {
                openModule(nextModule);
              } else if (!quizResult.passed && canReviewModule) {
                setView("quiz-ready");
              } else {
                setView("dashboard");
              }
            }}
          >
            {quizResult.passed
              ? nextModule && nextModule.id !== quizResult.moduleId
                ? "Continue to next module"
                : "Course complete"
              : canReviewModule
                ? "Try again"
                : "Course dashboard"}
            <span aria-hidden="true">→</span>
          </button>
        </div>
      </section>
    );
  }

  const lessonComplete = Boolean(
    moduleStates.get(activeModule.id)?.completedLessonCount > lessonIndex,
  );
  const learningComplete = Boolean(moduleStates.get(activeModule.id)?.learningCompleted);

  return (
    <section className="page-section awareness-academy">
      <button className="text-button academy-back" type="button" onClick={() => setView("dashboard")}>← Course dashboard</button>
      <div className="academy-learning-layout">
        <aside className="academy-lesson-nav workspace-card">
          <span className="section-eyebrow">MODULE {String(activeModule.number).padStart(2, "0")}</span>
          <h2>{activeModule.title}</h2>
          <p>{activeModule.description}</p>
          <div className="academy-lesson-nav-list">
            {activeModule.lessons.map((lesson, index) => {
              const isComplete = index < (moduleStates.get(activeModule.id)?.completedLessonCount || 0);
              const isLocked = index > (moduleStates.get(activeModule.id)?.completedLessonCount || 0);
              return <button type="button" key={lesson.id} className={index === lessonIndex ? "active" : ""} disabled={isLocked} onClick={() => setLessonIndex(index)}><span>{isComplete ? "✓" : String(index + 1).padStart(2, "0")}</span>{lesson.title}</button>;
            })}
          </div>
          <div className="academy-lesson-progress"><span>{moduleStates.get(activeModule.id)?.completedLessonCount || 0} of {activeModule.lessons.length} lessons</span><div><span style={{ width: `${((moduleStates.get(activeModule.id)?.completedLessonCount || 0) / activeModule.lessons.length) * 100}%` }} /></div></div>
        </aside>
        <article className="academy-lesson-content workspace-card">
          {activeLesson ? (
            <>
              <span className="section-eyebrow">LESSON {lessonIndex + 1} OF {activeModule.lessons.length}</span>
              <h1>{activeLesson.title}</h1>
              <h2>Learning objectives</h2>
              <ul className="academy-objectives">{activeLesson.objectives.map((objective) => <li key={objective}>{objective}</li>)}</ul>
              {activeLesson.sections.map((section) => (
                <section className="academy-lesson-section" key={section.heading}>
                  <h2>{section.heading}</h2>
                  {section.paragraphs.map((paragraph) => <p key={paragraph}>{paragraph}</p>)}
                  {section.example && <div className="academy-example"><strong>Scenario</strong><p>{section.example}</p></div>}
                  {section.tips?.length > 0 && <ul>{section.tips.map((tip) => <li key={tip}>{tip}</li>)}</ul>}
                </section>
              ))}
              <div className="academy-lesson-actions">
                <button className="secondary-button" type="button" disabled={lessonIndex === 0} onClick={() => setLessonIndex((index) => index - 1)}>Previous lesson</button>
                {lessonIndex < activeModule.lessons.length - 1 ? (
                  <button className="primary-button" type="button" onClick={() => {
                    if (!lessonComplete) markLessonComplete();
                    else setLessonIndex((index) => index + 1);
                  }} disabled={busy}>{busy ? "Saving…" : lessonComplete ? "Next lesson →" : "Mark lesson complete →"}</button>
                ) : (
                  <button className="primary-button" type="button" onClick={lessonComplete ? undefined : markLessonComplete} disabled={busy || lessonComplete}>{busy ? "Saving…" : lessonComplete ? "Lesson completed" : "Mark lesson complete"}</button>
                )}
              </div>
              {allLessonsComplete && !learningComplete && <div className="academy-complete-module">
                <p>All lessons are complete. Mark the learning material complete to unlock the module assessment.</p>
                <button className="secondary-button" type="button" disabled={busy} onClick={markModuleComplete}>{busy ? "Saving…" : "Mark Module as Completed"}</button>
              </div>}
              {learningComplete && <div className="academy-complete-module">
                <p>{activeModule.quiz ? "Learning completed. The quiz is now available." : "Introduction completed. The first scam-specific module is unlocked."}</p>
                {activeModule.quiz && <button className="secondary-button" type="button" onClick={() => setView("quiz-ready")}>Open module quiz</button>}
              </div>}
              {actionError && <div className="academy-error" role="alert">{actionError}</div>}
            </>
          ) : <p>This lesson could not be found.</p>}
        </article>
      </div>
    </section>
  );
}

export default AwarenessAcademy;
