import React, { useState } from "react";
import {
  BookMarked,
  Bot,
  GraduationCap,
  Layers,
  Settings,
} from "lucide-react";
import { WordFlowProvider, useWordFlow } from "./lib/store";
import { CoachView } from "./views/CoachView";
import { PlansView } from "./views/PlansView";
import { PracticeView } from "./views/PracticeView";
import { ReaderView } from "./views/ReaderView";
import { SettingsView } from "./views/SettingsView";
import { VocabView } from "./views/VocabView";
import type {
  CoachSubTab,
  MainTab,
  PlansSubTab,
  PracticeSubTab,
  VocabSubTab,
} from "./types/wordflow";

const TAB_TITLES: Record<MainTab, string> = {
  plans: "学习计划",
  practice: "练习与复习",
  vocab: "词库与统计",
  coach: "AI 助教",
};

const WordFlowShell: React.FC = () => {
  const { state, toast, setActivePlan } = useWordFlow();

  const [mainTab, setMainTab] = useState<MainTab>("plans");
  const [plansSub, setPlansSub] = useState<PlansSubTab>("list");
  const [practiceSub, setPracticeSub] = useState<PracticeSubTab>("review");
  const [vocabSub, setVocabSub] = useState<VocabSubTab>("mastered");
  const [coachSub, setCoachSub] = useState<CoachSubTab>("coach");
  const [readerPlanId, setReaderPlanId] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);

  const activePlan = state.plans.find((p) => p.id === state.active_plan_id);

  const headerTitle = showSettings
    ? "设置"
    : readerPlanId
    ? "材料阅读"
    : TAB_TITLES[mainTab];

  const headerSubtitle = showSettings
    ? "偏好 · 语音 · 云同步 · 备份"
    : readerPlanId
    ? state.plans.find((p) => p.id === readerPlanId)?.title || "学习材料"
    : mainTab === "vocab" && vocabSub === "mastered"
    ? "总熟词本 · 全局范围"
    : activePlan
    ? `当前：${activePlan.title}`
    : "全局范围";

  const navigateTab = (tab: MainTab) => {
    setShowSettings(false);
    setReaderPlanId(null);
    setMainTab(tab);
  };

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="top-brand">
          <div className="brand-mark">词</div>
          <div style={{ minWidth: 0 }}>
            <div className="top-title">{headerTitle}</div>
            <div className="top-subtitle">{headerSubtitle}</div>
          </div>
        </div>

        <button
          type="button"
          className={`icon-btn ${showSettings ? "active" : ""}`}
          aria-label="设置"
          onClick={() => {
            setReaderPlanId(null);
            setShowSettings((v) => !v);
          }}
        >
          <Settings size={18} />
        </button>
      </header>

      <main className="main-content">
        {showSettings ? (
          <SettingsView onBack={() => setShowSettings(false)} />
        ) : readerPlanId ? (
          <ReaderView planId={readerPlanId} onBack={() => setReaderPlanId(null)} />
        ) : mainTab === "plans" ? (
          <PlansView
            subTab={plansSub}
            onSubTabChange={setPlansSub}
            onOpenReader={(id) => setReaderPlanId(id)}
            onOpenPlanWords={(id) => {
              setActivePlan(id);
              setVocabSub("plan_words");
              setMainTab("vocab");
            }}
            onStartPractice={(kind) => {
              setPracticeSub(kind);
              setMainTab("practice");
            }}
          />
        ) : mainTab === "practice" ? (
          <PracticeView
            subTab={practiceSub}
            onSubTabChange={setPracticeSub}
            onGoImport={() => {
              setPlansSub("import");
              setMainTab("plans");
            }}
          />
        ) : mainTab === "vocab" ? (
          <VocabView subTab={vocabSub} onSubTabChange={setVocabSub} />
        ) : (
          <CoachView subTab={coachSub} onSubTabChange={setCoachSub} />
        )}
      </main>

      <nav className="bottom-nav" aria-label="主导航">
        {[
          { id: "plans" as MainTab, label: "计划", icon: <Layers size={19} /> },
          { id: "practice" as MainTab, label: "练习", icon: <GraduationCap size={19} /> },
          { id: "vocab" as MainTab, label: "词库", icon: <BookMarked size={19} /> },
          { id: "coach" as MainTab, label: "助教", icon: <Bot size={19} /> },
        ].map((item) => {
          const isActive = !showSettings && !readerPlanId && mainTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${isActive ? "active" : ""}`}
              onClick={() => navigateTab(item.id)}
            >
              <span className="nav-pill">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {toast ? (
        <div className="toast" role="status">
          {toast}
        </div>
      ) : null}
    </div>
  );
};

export const App: React.FC = () => (
  <WordFlowProvider>
    <WordFlowShell />
  </WordFlowProvider>
);

export default App;
