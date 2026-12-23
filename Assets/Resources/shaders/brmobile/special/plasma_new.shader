Shader "BRMobile/Special/Plasma_New" {
	Properties {
		_MainColor ("MainColor", Vector) = (1,1,1,1)
		_NoiseMap01 ("Noise Map 01", 2D) = "white" {}
		_GlowMap01 ("Glow Map 01", 2D) = "white" {}
		_GlowMap02 ("Glow Map 02", 2D) = "white" {}
		_PlasmaStrength ("Plasma Strength", Range(0, 10)) = 1
		_Alpha1 ("Alpha 1", Range(-10, 10)) = 1.5
		_Alpha2 ("Alpha 2", Range(-10, 10)) = 0.5
		_DistortStrength ("Distort Strength", Range(0, 0.1)) = 0.005
		_EdgeWidth ("Edge width", Range(0, 10)) = 1.5
		_EdgeStrength ("Edge strength", Range(0, 2)) = 0.6
		_EdgeGrad ("Edge gradient", Range(1, 100)) = 1.5
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType" = "Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
			};

			struct Vertex_Stage_Output
			{
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			float4 frag(Vertex_Stage_Output input) : SV_TARGET
			{
				return float4(1.0, 1.0, 1.0, 1.0); // RGBA
			}

			ENDHLSL
		}
	}
}