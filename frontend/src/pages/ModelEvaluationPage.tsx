import React, { useEffect, useState } from 'react';
import { BarChart3, Info, Loader2 } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { FeatureHeroBanner } from '../components/FeatureHeroBanner';
import { api } from '../services/api';

export const ModelEvaluationPage: React.FC = () => {
  const [evalData, setEvalData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .getModelEvaluations()
      .then(setEvalData)
      .catch((err) => setError(err.message || 'Failed to load model evaluations.'))
      .finally(() => setLoading(false));
  }, []);

  const chartData = (evalData?.models || []).map((m: any) => ({
    name: m.model_name.replace(' Classifier', '').replace(' Detector', ''),
    Train: Math.round((m.training_metrics?.f1_score || 0) * 100),
    ValidationCV: Math.round((m.validation_metrics?.mean_f1_score || 0) * 100),
    TestF1: Math.round((m.test_metrics?.f1_score || 0) * 100),
  }));

  return (
    <div className="space-y-6">
      <FeatureHeroBanner
        title="AI Model Performance & Evaluation Center"
        subtitle="Inspect transparent, real scikit-learn classification metrics computed on stratified training, 5-fold cross-validation, and held-out test splits — with zero fabricated percentages and full confusion matrices."
        badge="Reproducible ML Benchmarks"
        visualKind="modelEval"
        Icon={BarChart3}
        workflowSteps={[
          'Splits curated benchmark & feature-calibrated datasets 75% Train / 25% Held-Out Test.',
          'Runs 5-fold Stratified Cross-Validation on training splits.',
          'Reports exact Accuracy, Precision, Recall, F1, ROC-AUC & Confusion Matrices.',
        ]}
      />

      {loading ? (
        <div className="saas-card rounded-2xl p-8 flex items-center gap-2 font-sans text-sm text-[#475569]">
          <Loader2 className="h-5 w-5 animate-spin text-[#2563EB]" /> Computing sklearn evaluation reports...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 font-sans text-sm text-[#B91C1C]">
          {error}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-start gap-2.5 rounded-xl border border-[#BFDBFE] bg-[#EFF6FF] p-4 font-sans text-xs text-[#123B70]">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
            <span>{evalData.methodology_note}</span>
          </div>

          <div className="saas-card rounded-2xl p-6">
            <h2 className="mb-4 font-display text-lg font-bold text-[#123B70]">
              Train vs Cross-Validation vs Held-Out Test F1-Score (%)
            </h2>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#334155' }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#334155' }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="Train" name="Training F1 (%)" fill="#93C5FD" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="ValidationCV" name="5-Fold CV F1 (%)" fill="#2563EB" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="TestF1" name="Held-Out Test F1 (%)" fill="#123B70" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {(evalData?.models || []).map((m: any) => {
              const cm = m.test_metrics?.confusion_matrix?.matrix || [[0, 0], [0, 0]];
              return (
                <div key={m.model_id} className="saas-card rounded-2xl p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-display text-lg font-bold text-[#123B70]">{m.model_name}</h3>
                      <div className="font-mono text-[11px] text-[#64748B]">
                        Version: {m.version} • Eval: {m.evaluation_date?.slice(0, 10)}
                      </div>
                    </div>
                    <span className="rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-1 font-mono text-xs font-bold text-[#123B70]">
                      Test Acc: {(m.test_metrics.accuracy * 100).toFixed(1)}%
                    </span>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 text-xs space-y-1">
                    <div className="font-sans font-bold text-[#123B70]">Dataset: {m.dataset_info.name}</div>
                    <div className="font-mono text-[11px] text-[#475569]">
                      Samples: {m.dataset_info.total_samples} total ({m.dataset_info.train_samples} train / {m.dataset_info.test_samples} test)
                    </div>
                    <p className="font-serif text-[11px] text-[#64748B]">{m.dataset_info.disclosure}</p>
                  </div>

                  {/* Separate Train / Validation / Test Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full text-left font-sans text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-[#64748B]">
                          <th className="py-1.5">Split</th>
                          <th className="py-1.5">Accuracy</th>
                          <th className="py-1.5">Precision</th>
                          <th className="py-1.5">Recall</th>
                          <th className="py-1.5">F1</th>
                          <th className="py-1.5">ROC-AUC</th>
                        </tr>
                      </thead>
                      <tbody className="font-mono text-[11px]">
                        <tr className="border-b border-slate-100">
                          <td className="py-1.5 font-sans font-semibold text-[#172B4D]">Training</td>
                          <td>{(m.training_metrics.accuracy * 100).toFixed(1)}%</td>
                          <td>{(m.training_metrics.precision * 100).toFixed(1)}%</td>
                          <td>{(m.training_metrics.recall * 100).toFixed(1)}%</td>
                          <td>{(m.training_metrics.f1_score * 100).toFixed(1)}%</td>
                          <td>{m.training_metrics.roc_auc ?? 'N/A'}</td>
                        </tr>
                        <tr className="border-b border-slate-100">
                          <td className="py-1.5 font-sans font-semibold text-[#2563EB]">5-Fold CV</td>
                          <td>{(m.validation_metrics.mean_accuracy * 100).toFixed(1)}%</td>
                          <td>—</td>
                          <td>—</td>
                          <td>{(m.validation_metrics.mean_f1_score * 100).toFixed(1)}%</td>
                          <td>—</td>
                        </tr>
                        <tr className="font-bold text-[#123B70]">
                          <td className="py-1.5 font-sans">Held-Out Test</td>
                          <td>{(m.test_metrics.accuracy * 100).toFixed(1)}%</td>
                          <td>{(m.test_metrics.precision * 100).toFixed(1)}%</td>
                          <td>{(m.test_metrics.recall * 100).toFixed(1)}%</td>
                          <td>{(m.test_metrics.f1_score * 100).toFixed(1)}%</td>
                          <td>{m.test_metrics.roc_auc ?? 'N/A'}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>

                  {/* Confusion Matrix */}
                  <div className="rounded-xl border border-slate-200 bg-white p-3">
                    <div className="mb-2 font-sans text-[11px] font-bold uppercase text-[#64748B]">
                      Test Confusion Matrix
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-center font-mono text-xs">
                      <div className="rounded-lg bg-green-50 p-2 text-[#16A34A]">TN: {cm[0][0]}</div>
                      <div className="rounded-lg bg-amber-50 p-2 text-[#B45309]">FP: {cm[0][1]}</div>
                      <div className="rounded-lg bg-amber-50 p-2 text-[#B45309]">FN: {cm[1][0]}</div>
                      <div className="rounded-lg bg-blue-50 p-2 text-[#123B70]">TP: {cm[1][1]}</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
