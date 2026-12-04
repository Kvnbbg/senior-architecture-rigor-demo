/**
 * Composant React strictement typé pour l'affichage et l'édition d'un profil utilisateur.
 * - Aucun `any`
 * - Props étanches via interfaces précises
 * - États discriminés
 * - Styles Tailwind uniquement (pas de CSS modules ou styles inline non contrôlés)
 * - Contrats de données alignés sur les modèles backend (Pydantic)
 */

import React, { useState, useCallback } from "react";

// === Types étanches alignés sur le backend ===
export type UserRole = "viewer" | "editor" | "admin";
export type UserStatus = "pending" | "active" | "suspended" | "archived";

export interface User {
  id: string; // UUID
  email: string;
  full_name: string;
  role: UserRole;
  status: UserStatus;
  created_at: string; // ISO
  updated_at: string;
}

export interface UserUpdatePayload {
  full_name?: string;
  role?: UserRole;
}

type LoadingState = { kind: "idle" } | { kind: "loading" } | { kind: "error"; message: string };

interface UserProfileProps {
  user: User;
  onUpdate: (id: string, payload: UserUpdatePayload) => Promise<User>;
  onTransition: (id: string, target: UserStatus, reason: string) => Promise<User>;
  canEdit?: boolean;
}

export const UserProfile: React.FC<UserProfileProps> = ({
  user,
  onUpdate,
  onTransition,
  canEdit = false,
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [draftName, setDraftName] = useState(user.full_name);
  const [draftRole, setDraftRole] = useState<UserRole>(user.role);
  const [state, setState] = useState<LoadingState>({ kind: "idle" });

  const handleSave = useCallback(async () => {
    if (draftName.length < 2) {
      setState({ kind: "error", message: "Le nom doit faire au moins 2 caractères" });
      return;
    }
    setState({ kind: "loading" });
    try {
      const updated = await onUpdate(user.id, {
        full_name: draftName,
        role: draftRole,
      });
      setIsEditing(false);
      setState({ kind: "idle" });
      // Note : dans un vrai app, on remonterait l'état via callback ou query invalidation
    } catch (err) {
      setState({
        kind: "error",
        message: err instanceof Error ? err.message : "Erreur inconnue",
      });
    }
  }, [draftName, draftRole, onUpdate, user.id]);

  const statusColor = {
    pending: "bg-yellow-100 text-yellow-800",
    active: "bg-green-100 text-green-800",
    suspended: "bg-orange-100 text-orange-800",
    archived: "bg-gray-100 text-gray-800",
  } as const;

  return (
    <div className="max-w-md mx-auto bg-white shadow-lg rounded-lg p-6 border border-gray-200">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">{user.full_name}</h2>
          <p className="text-sm text-gray-500">{user.email}</p>
        </div>
        <span className={`px-2 py-1 text-xs font-medium rounded-full ${statusColor[user.status]}`}>
          {user.status.toUpperCase()}
        </span>
      </div>

      {isEditing ? (
        <div className="space-y-3">
          <input
            type="text"
            value={draftName}
            onChange={(e) => setDraftName(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            minLength={2}
          />
          <select
            value={draftRole}
            onChange={(e) => setDraftRole(e.target.value as UserRole)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md"
          >
            <option value="viewer">Viewer</option>
            <option value="editor">Editor</option>
            <option value="admin">Admin</option>
          </select>
          <div className="flex gap-2">
            <button
              onClick={handleSave}
              disabled={state.kind === "loading"}
              className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
            >
              {state.kind === "loading" ? "Sauvegarde…" : "Sauvegarder"}
            </button>
            <button
              onClick={() => setIsEditing(false)}
              className="px-4 py-2 bg-gray-200 text-gray-800 rounded-md"
            >
              Annuler
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-2">
          <p className="text-sm">
            <span className="font-medium">Rôle :</span> {user.role}
          </p>
          <p className="text-xs text-gray-400">
            Créé le {new Date(user.created_at).toLocaleDateString("fr-FR")}
          </p>
          {canEdit && user.status !== "archived" && (
            <button
              onClick={() => setIsEditing(true)}
              className="mt-2 px-3 py-1 text-sm bg-indigo-600 text-white rounded hover:bg-indigo-700"
            >
              Éditer
            </button>
          )}
        </div>
      )}

      {state.kind === "error" && (
        <p className="mt-3 text-sm text-red-600">{state.message}</p>
      )}
    </div>
  );
};

export default UserProfile;
