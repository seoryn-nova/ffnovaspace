Shader "BRMobile/Environment/Mobile_Foam" {
	Properties {
		[Enum(SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _SourceAlpha ("Source", Float) = 5
		[Enum(SrcAlpha, 5, One, 1, OneMinusSrcAlpha, 10)] _DestAlpha ("Dest", Float) = 1
		[NoScaleOffset] _Watermap ("Water Map", 2D) = "white" {}
		[NoScaleOffset] _Noisemap ("Noise Map", 2D) = "" {}
		[NoScaleOffset] _Noisemap2 ("Noise Map2", 2D) = "" {}
		[Header(Tilling WaterMap(X) NormalMap(Y) NoiseMap(Z) NoiseMap2(W))] _Tilling ("", Vector) = (1,1,1,10)
		[Header(Speed WaterSpeed(XY) WaveSpeed(ZW))] _Speed ("", Vector) = (1,1,1,1)
		_FoamRange ("Foam Range", Range(0, 2)) = 1
		_WaveFoam ("Wave Foam", Range(0, 1)) = 0
		_WaveFoamIntensity ("Wave Foam Intensity", Range(0, 1)) = 1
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