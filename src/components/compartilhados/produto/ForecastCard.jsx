import React from 'react';
import { Clock3, Sparkles, TriangleAlert } from 'lucide-react';

const methods = { configured: 'Duração configurada pela unidade', historical: 'Histórico de atendimentos', catboost: 'Previsão por modelo de duração' };
export default function ForecastCard({ forecast, compact = false }) {
  if (!forecast) return <p className="tf-muted tf-forecast-empty">Previsão indisponível. Acompanhe a confirmação e a capacidade da unidade.</p>;
  const low = Math.max(0, Math.floor(forecast.lower_minutes));
  const high = Math.max(low, Math.ceil(forecast.upper_minutes));
  const minutes = high <= 1 ? 'Chamada próxima' : `${low}–${high} min`;
  if (compact) return <small className="tf-muted">{forecast.stale ? 'Estimativa aguardando atualização' : minutes} · {methods[forecast.method]}</small>;
  return <section className={`tf-forecast ${forecast.stale ? 'tf-forecast-stale' : ''}`} aria-label="Previsão de chamada"><div className="tf-page-heading"><h4><Clock3 size={16} />PREVISÃO DE CHAMADA</h4>{forecast.experimental && <span className="tf-badge">Modelo experimental</span>}</div><strong>{forecast.stale ? 'Atualização pendente' : minutes}</strong><p>{methods[forecast.method] || 'Estimativa da unidade'}</p><small>{forecast.stale ? <TriangleAlert size={14} /> : <Sparkles size={14} />}{forecast.stale ? 'A fila mudou ou a estimativa está antiga. Aguarde a atualização.' : 'Faixa estimada, sujeita à prioridade, pausas e duração dos atendimentos.'}</small><small>Atualizada às {new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' }).format(new Date(forecast.generated_at))}</small></section>;
}
