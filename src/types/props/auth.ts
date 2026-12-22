import type * as React from "react";

export interface AuthFieldProps extends Omit<React.ComponentProps<"input">, "onChange" | "ref"> {
  id: string;
  label: string;
  onChange: (value: string) => void;
}

export interface AuthLayoutProps {
  heading: string;
  subheading: string;
  children: React.ReactNode;
}

/** The success / error result shown under an account form. */
export interface AuthMessageProps {
  message: string;
  type: "success" | "error";
}

export interface ModeLinkProps {
  label: string;
  disabled: boolean;
  onClick: () => void;
}
